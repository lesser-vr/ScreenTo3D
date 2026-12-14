import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { gen, property } from "@anomaly/tear/pbt";
import { propTest } from "@anomaly/tear/pbt/node";

const probe = fileURLToPath(new URL("rotation_probe.py", import.meta.url));
const python = process.env.SCREENTO3D_TEST_PYTHON
  ?? fileURLToPath(new URL("../../../out/desktop-python/python.exe", import.meta.url));
const evenWidth = gen.int({ min: 32, max: 40 }).map((value) => value * 2);
const evenHeight = gen.int({ min: 16, max: 30 }).map((value) => value * 2);
const rotation = gen.constantFrom(0, 90, 180, 270);
const layout = gen.constantFrom("full-sbs", "half-sbs", "full-tb", "half-tb");

function agree(width, height, degrees, outputLayout = "full-sbs") {
  const result = JSON.parse(execFileSync(python, [probe, width, height, degrees, outputLayout], {
    encoding: "utf8",
    timeout: 25000,
    windowsHide: true,
  }));
  assert.deepEqual(result.probe, result.decoded, "probe-matches-decoded-frame");
}

propTest("MP4 display rotation preserves decode geometry", { maxRuns: 40 },
  property(evenWidth, evenHeight, rotation, (width, height, degrees) => agree(width, height, degrees))
    .example([64, 32, 90]));

propTest("MP4 rotation keeps decoder geometry across stereo layouts", { maxRuns: 48 },
  property(
    evenWidth,
    evenHeight,
    gen.constantFrom(-270, -90.6, -90, -89.6, 0, 45, 89, 89.6, 90.6, 91, 180, 270),
    layout,
    (width, height, degrees, outputLayout) => agree(width, height, degrees, outputLayout),
  )
    .example([64, 32, 89.6, "half-sbs"])
    .example([64, 32, -90, "full-tb"])
    .example([64, 32, 90.6, "half-tb"]));
