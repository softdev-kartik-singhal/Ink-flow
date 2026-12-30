import { chromium } from "playwright-core";
const browser = await chromium.launch({ channel: "chrome", headless: true });
try {
  const page = await browser.newPage();
  page.setDefaultTimeout(7000);
  page.on("pageerror", (e) => console.error(e));
  await page.goto("http://127.0.0.1:8173");
  await page.locator(".react-flow__node").first().waitFor();
  await page.getByRole("checkbox").check();
  await page.getByText("Validate & save").click();
  await page.getByText("Run trace").click();
  await page.getByText("Output · odd (end)").waitFor();
  const download = page.waitForEvent("download");
  await page.getByText("Export .py").click();
  if ((await download).suggestedFilename() !== "inkflow.py")
    throw Error("download");
  await page.getByRole("button", { name: "swapped" }).click();
  await page.getByLabel("yes", { exact: true }).selectOption("C");
  await page.getByLabel("no", { exact: true }).selectOption("D");
  await page.getByRole("checkbox").check();
  await page.getByText("Validate & save").click();
  await page.getByText("Run trace").click();
  await page.getByText("Output · odd (end)").waitFor();
  await page.setViewportSize({ width: 390, height: 844 });
  if (await page.evaluate(() => document.body.scrollWidth > 390))
    throw Error("mobile overflow");
  await page.locator("input[type=file]").setInputFiles("../fixtures/read.png");
  await page
    .getByText("Photo review", { exact: true })
    .waitFor({ timeout: 30000 });
  await page.getByRole("checkbox").check();
  await page.getByText("Validate & save").click();
  await page.getByText("Run trace").click();
  await page.getByText("Output · 7 (end)").waitFor();
  console.log(
    "trace, mobile width, upload passed",
    await page.locator(".react-flow__node").allTextContents(),
  );
} finally {
  await browser.close();
}
