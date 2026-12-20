"""Exercise migrations and restart persistence in a disposable PostgreSQL cluster."""

import os
import secrets
import socket
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from app import create_app


def verify():
    with TemporaryDirectory(dir="instance") as folder:
        root = Path(folder).resolve()
        password = secrets.token_hex(32)
        key = root / "pw"
        key.write_text(password)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        dbdir = str(root / "pg")
        subprocess.run(
            [
                "initdb",
                "-D",
                dbdir,
                "-U",
                "machina",
                "-A",
                "scram-sha-256",
                "--pwfile",
                str(key),
                "--no-locale",
                "-E",
                "UTF8",
            ],
            check=True,
        )
        key.unlink()
        ctl = ["pg_ctl", "-D", dbdir, "-w"]
        start = [
            *ctl,
            "-l",
            str(root / "server.log"),
            "-o",
            f"-h 127.0.0.1 -p {port}" + (f" -k '{root}'" if os.name != "nt" else ""),
            "start",
        ]
        subprocess.run(start, check=True)
        try:
            config = {
                "SQLALCHEMY_DATABASE_URI": f"postgresql+psycopg2://machina:{password}@127.0.0.1:{port}/postgres"
            }
            app = create_app(config)
            for command in (["db", "upgrade"], ["seed"]):
                result = app.test_cli_runner().invoke(args=command)
                if result.exit_code:
                    raise RuntimeError(result.output) from result.exception

            def fleet(server):
                c = server.test_client()
                assert c.post("/api/auth/demo").status_code == 200
                return c.get("/api/fleet").json

            before = fleet(app)
            assert len(before["items"]) == 6
            subprocess.run([*ctl, "stop"], check=True)
            subprocess.run(start, check=True)
            assert fleet(create_app(config)) == before
            print("PostgreSQL migration, seeding, restart and fleet comparison passed")
        finally:
            if (root / "pg" / "postmaster.pid").exists():
                subprocess.run([*ctl, "stop"], check=True)


if __name__ == "__main__":
    os.makedirs("instance", exist_ok=True)
    verify()
