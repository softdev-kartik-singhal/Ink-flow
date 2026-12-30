import { createWorker, PSM } from "tesseract.js";
import { resolve } from "node:path";
import { readFileSync } from "node:fs";
const lines = readFileSync(0, "utf8").trim().split("\n");
const worker = await createWorker("eng", 1, {
  langPath: resolve("web/node_modules/@tesseract.js-data/eng/4.0.0"),
  cacheMethod: "none",
});
try {
  await worker.setParameters({ tessedit_pageseg_mode: PSM.SINGLE_LINE });
  const texts = [];
  for (const line of lines) {
    const { data } = await worker.recognize(Buffer.from(line, "base64"));
    texts.push(data.text.trim().slice(0, 256));
  }
  console.log(JSON.stringify(texts));
} finally {
  await worker.terminate();
}
