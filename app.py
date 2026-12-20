import csv
import hashlib
import io
import json
import os
import secrets
from datetime import UTC, datetime
from pathlib import Path
from typing import ClassVar

import joblib
import numpy as np
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from flask import Blueprint, Flask, abort, request, send_from_directory
from flask_cors import CORS
from flask_jwt_extended import (
    JWTManager,
    create_access_token,
    create_refresh_token,
    get_jwt,
    get_jwt_identity,
    jwt_required,
    set_access_cookies,
    set_refresh_cookies,
    unset_jwt_cookies,
)
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

from engine import predict

db = SQLAlchemy()
ph = PasswordHasher()
api = Blueprint("api", __name__, url_prefix="/api")


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(254), unique=True, nullable=False)
    password = db.Column(db.Text)
    role = db.Column(db.String, default="engineer")
    epoch = db.Column(db.Integer, default=0)


class Asset(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    owner = db.Column(db.ForeignKey("user.id"), index=True, nullable=False)
    name = db.Column(db.String(80), nullable=False)
    revision = db.Column(db.Integer, nullable=False, default=1)
    __mapper_args__: ClassVar = {"version_id_col": revision}


class Reading(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    asset = db.Column(db.ForeignKey("asset.id"), index=True, nullable=False)
    cycle = db.Column(db.Integer, nullable=False)
    raw = db.Column(db.JSON)
    result = db.Column(db.JSON)
    __table_args__ = (db.UniqueConstraint("asset", "cycle"),)


class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    asset = db.Column(db.ForeignKey("asset.id"), index=True, nullable=False)
    title = db.Column(db.String(180))
    kind = db.Column(db.String)
    status = db.Column(db.String, default="Open")
    created = db.Column(db.DateTime, default=lambda: datetime.now(UTC))


def me():
    return db.session.get(User, int(get_jwt_identity()))


def asset(i, write=False):
    a = db.get_or_404(Asset, i)
    if a.owner != me().id and me().role != "admin":
        abort(403)
    if write and me().role == "viewer":
        abort(403)
    return a


def ingest(a, rows):
    hist = (
        Reading.query.filter_by(asset=a.id)
        .order_by(Reading.cycle.desc())
        .limit(bundle["window"])
        .all()
    )
    last = hist[0].cycle if hist else 0
    if not 1 <= len(rows) <= 500:
        abort(400)
    for row in rows:
        if (
            len(row) != 26
            or row[1] != last + 1
            or not np.isfinite(row).all()
            or max(map(abs, row)) > 1e7
        ):
            abort(400)
        last += 1
    a.revision += 1
    results = predict(np.array([r.raw for r in hist[::-1]] + rows), bundle)[
        -len(rows) :
    ]
    prev = hist[0].result if hist else {}
    for row, r in zip(rows, results):
        r["time"] = datetime.now(UTC).isoformat()
        db.session.add(Reading(asset=a.id, cycle=r["cycle"], raw=row, result=r))
        if (r["failure"] and not prev.get("failure")) or (
            r["status"] != "Healthy" and r["status"] != prev.get("status")
        ):
            db.session.add(
                Event(
                    asset=a.id,
                    title=f"Cycle {r['cycle']} · {r['status']} · risk {r['risk']:.1%}",
                    kind="Alert",
                )
            )
        prev = r


@api.get("/health")
def health():
    return {"model": bundle["version"]}


@api.post("/auth/<mode>")
def auth(mode):
    if mode == "demo":
        user = User.query.filter_by(
            role="viewer", email="demo@machina.invalid"
        ).first_or_404()
    else:
        d = request.get_json()
        email = str(d.get("email", "")).strip().lower()
        password = d.get("password", "")
        if (
            not isinstance(password, str)
            or not 10 <= len(password) <= 128
            or "@" not in email
            or len(email) > 254
            or email.endswith(".invalid")
        ):
            abort(400)
        user = User.query.filter_by(email=email).first()
        if mode == "register":
            if user:
                abort(409)
            user = User(email=email, password=ph.hash(password))
            db.session.add(user)
            db.session.commit()
        elif mode == "login":
            if not user:
                abort(401)
            try:
                ph.verify(user.password, password)
            except VerifyMismatchError:
                abort(401)
        else:
            abort(404)
    return issue_session(user)


def issue_session(user):
    from flask import jsonify

    res = jsonify(ok=True)
    if user.role != "viewer":
        set_refresh_cookies(
            res,
            create_refresh_token(
                identity=str(user.id), additional_claims={"epoch": user.epoch}
            ),
        )
    else:
        unset_jwt_cookies(res)
    set_access_cookies(
        res,
        create_access_token(
            identity=str(user.id), additional_claims={"epoch": user.epoch}
        ),
    )
    return res


@api.post("/refresh")
@jwt_required(refresh=True)
def refresh():
    user = me()
    changed = User.query.filter_by(id=user.id, epoch=get_jwt()["epoch"]).update(
        {User.epoch: User.epoch + 1}, synchronize_session=False
    )
    if not changed:
        abort(401)
    db.session.refresh(user)
    response = issue_session(user)
    db.session.commit()
    return response


@api.post("/logout")
@jwt_required()
def logout():
    from flask import jsonify

    if me().role != "viewer":
        User.query.filter_by(id=me().id).update({User.epoch: User.epoch + 1})
        db.session.commit()
    res = jsonify(ok=True)
    unset_jwt_cookies(res)
    return res


@api.get("/fleet")
@jwt_required()
def fleet():
    user = me()
    items = []
    for a in (
        Asset.query if user.role == "admin" else Asset.query.filter_by(owner=user.id)
    ):
        row = Reading.query.filter_by(asset=a.id).order_by(Reading.cycle.desc()).first()
        items.append(dict(id=a.id, name=a.name, **(row.result if row else {})))
    events = [
        {
            "id": e.id,
            "name": a.name,
            "title": e.title,
            "status": e.status,
            "kind": e.kind,
            "asset": a.id,
            "date": e.created.isoformat(),
        }
        for e, a in db.session.query(Event, Asset)
        .join(Asset, Event.asset == Asset.id)
        .filter(Asset.id.in_([i["id"] for i in items]))
        .order_by(Event.id.desc())
    ]
    return {"email": user.email, "role": user.role, "items": items, "events": events}


@api.post("/assets")
@jwt_required()
def create():
    if me().role == "viewer":
        abort(403)
    name = str(request.json.get("name", "")).strip()
    if not 1 <= len(name) <= 80:
        abort(400)
    a = Asset(name=name, owner=me().id)
    db.session.add(a)
    db.session.commit()
    return {"id": a.id}


@api.route("/assets/<int:i>", methods=["GET", "POST", "PATCH"])
@jwt_required()
def detail(i):
    a = asset(i, request.method != "GET")
    if request.method == "GET":
        return [
            dict(**r.result, raw=r.raw)
            for r in Reading.query.filter_by(asset=i).order_by(Reading.cycle)
        ]
    if request.method == "PATCH":
        name = str(request.json["name"]).strip()
        if not 1 <= len(name) <= 80:
            abort(400)
        a.name = name
    else:
        try:
            if request.is_json:
                rows = request.json["rows"]
            else:
                rows = list(csv.reader(io.StringIO(request.data.decode("utf-8-sig"))))
            rows = [list(map(float, r)) for r in rows]
            if any(r[0] != rows[0][0] for r in rows):
                abort(400)
            ingest(a, rows)
        except (ValueError, TypeError, IndexError, KeyError, csv.Error):
            abort(400)
    db.session.commit()
    return {"ok": True}


@api.post("/orders/<int:i>")
@jwt_required()
def order(i):
    asset(i, True)
    title = str(request.json.get("title", "")).strip()
    if not 1 <= len(title) <= 180:
        abort(400)
    db.session.add(Event(asset=i, title=title, kind="Work order"))
    db.session.commit()
    return {"ok": True}


@api.post("/events/<int:i>")
@jwt_required()
def advance(i):
    e = db.get_or_404(Event, i)
    asset(e.asset, True)
    e.status = (
        ("Acknowledged" if e.kind == "Alert" else "In progress")
        if e.status == "Open"
        else "Closed"
    )
    db.session.commit()
    return {"ok": True}


@api.get("/metrics")
@jwt_required()
def metrics():
    return report


def create_app(config=None):
    global bundle, report
    app = Flask(
        __name__, static_folder="frontend/dist/assets", static_url_path="/assets"
    )
    prod = os.getenv("MACHINA_ENV") == "production"
    app.config.update(
        SQLALCHEMY_DATABASE_URI=os.environ["DATABASE_URL"]
        .replace("postgresql://", "postgresql+psycopg2://", 1)
        .replace("postgres://", "postgresql+psycopg2://", 1)
        if prod
        else "sqlite:///machina.db",
        JWT_SECRET_KEY=os.environ["JWT_SECRET_KEY"] if prod else secrets.token_hex(32),
        JWT_TOKEN_LOCATION=["cookies"],
        JWT_REFRESH_COOKIE_PATH="/api/refresh",
        JWT_COOKIE_SECURE=prod,
        MAX_CONTENT_LENGTH=500000,
    )
    app.config.update(config or {})
    db.init_app(app)
    Migrate(app, db)
    jwt = JWTManager(app)

    @jwt.token_in_blocklist_loader
    def revoked(header, payload):
        u = db.session.get(User, int(payload["sub"]))
        return not u or payload.get("epoch") != u.epoch

    Limiter(
        get_remote_address,
        app=app,
        default_limits=["120/minute"],
        storage_uri=os.environ["REDIS_URL"] if prod else "memory://",
    )
    if os.getenv("FRONTEND_URL"):
        CORS(app, origins=[os.environ["FRONTEND_URL"]], supports_credentials=True)
    report = json.loads(Path("metrics.json").read_text())
    p = Path("artifacts/v1/bundle")
    if hashlib.sha256(p.read_bytes()).hexdigest() != report["sha256"]:
        raise RuntimeError("Artifact mismatch")
    bundle = joblib.load(p)
    app.register_blueprint(api)

    @app.get("/")
    @app.get("/<path:path>")
    def spa(path=""):
        if path.startswith("api/"):
            abort(404)
        return send_from_directory("frontend/dist", "index.html")

    @app.cli.command()
    def seed():
        db.create_all()
        if User.query.filter_by(role="viewer").first():
            return
        u = User(email="demo@machina.invalid", role="viewer")
        db.session.add(u)
        db.session.flush()
        data = np.load("data/train.npy")
        for n, end in enumerate([85, 18, 3, 65, 26, 108], 81):
            a = Asset(name=f"Turbofan · FD-{n:03}", owner=u.id)
            db.session.add(a)
            db.session.flush()
            ingest(a, data[data[:, 0] == n][:-end].tolist())
        db.session.commit()

    return app
