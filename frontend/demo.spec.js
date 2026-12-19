const { test, expect } = require("@playwright/test");
test.use({ channel: process.env.CHANNEL || "chrome" });
test("read-only fleet", async ({ page }) => {
  if (process.env.BRIDGE) {
    test.setTimeout(120000);
    const child = require("child_process").spawn(
      process.env.BRIDGE,
      ["bridge.py"],
      { cwd: ".." },
    );
    const lines = require("readline")
      .createInterface({ input: child.stdout })
      [Symbol.asyncIterator]();
    let queue = Promise.resolve();
    page.on("close", () => child.kill());
    await page.route(
      "http://127.0.0.1:5050/**",
      (route) =>
        (queue = queue.then(async () => {
          const req = route.request();
          child.stdin.write(
            JSON.stringify({
              path: new URL(req.url()).pathname,
              headers: req.headers(),
              data: req.postData(),
              method: req.method(),
            }) + "\n",
          );
          const { csrf, body, ...params } = JSON.parse(
            (await lines.next()).value,
          );
          if (csrf)
            await page
              .context()
              .addCookies([
                {
                  name: "csrf_access_token",
                  value: csrf,
                  url: "http://127.0.0.1:5050",
                },
              ]);
          await route.fulfill({ ...params, body: Buffer.from(body, "base64") });
        })),
    );
  }
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("http://127.0.0.1:5050");
  await page.getByText("Explore demo").click();
  await expect(page.getByText("Engine inventory")).toBeVisible();
  await page.screenshot({ path: "../screenshots/fleet.png" });
  await page
    .getByText(/Turbofan/)
    .first()
    .click();
  await expect(page.getByText("Sensor associations")).toBeVisible();
  await page.getByText("Replay cycles").click();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.screenshot({ path: "../screenshots/mobile.png", fullPage: true });
  await page.getByText("Sign out").click();
  await expect(page.getByText("Explore demo")).toBeVisible();
  expect(errors).toEqual([]);
});
