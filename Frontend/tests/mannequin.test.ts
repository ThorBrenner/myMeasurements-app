import assert from "node:assert/strict";
import { test } from "node:test";
import { buildMannequin, ringPoint, triangulate, type Ring } from "../src/lib/mannequin";

const input = {
  height_cm: 175,
  chest_cm: 96.1,
  waist_cm: 89.7,
  hip_cm: 93.2,
  thigh_cm: 55.4,
  calf_cm: 36.8,
  ankle_cm: 22.1,
  bicep_cm: 30.9,
  forearm_cm: 26.4,
  wrist_cm: 16.5,
  shoulder_breadth_cm: 42.3,
  arm_length_cm: 59.8,
  leg_length_cm: 80.2,
  shoulder_to_crotch_cm: 65.1,
};

const distance = (p: number[], q: number[]) => Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]);

const perimeter = (ring: Ring) => {
  let total = 0;
  const steps = 720;
  for (let i = 0; i < steps; i++) {
    total += distance(
      ringPoint(ring, (2 * Math.PI * i) / steps),
      ringPoint(ring, (2 * Math.PI * (i + 1)) / steps),
    );
  }
  return total;
};

test("every measurement of the analysis has a marker with its value", () => {
  const { markers, warnings } = buildMannequin(input);

  assert.deepEqual(warnings, []);
  assert.deepEqual(markers.map((m) => m.field).sort(), Object.keys(input).sort());
  for (const marker of markers) {
    const expected = input[marker.field as keyof typeof input];
    const actual =
      marker.kind === "ring"
        ? perimeter(marker.ring)
        : distance(marker.points[0], marker.points[1]);
    assert.ok(Math.abs(actual - expected) < 0.05, `${marker.field}: ${actual} != ${expected}`);
  }
});

test("the surface passes through the measured sections", () => {
  const { tubes, markers } = buildMannequin(input);
  const waist = markers.find((m) => m.field === "waist_cm");
  assert.ok(waist && waist.kind === "ring");
  const { positions } = triangulate(tubes[0], 48, 8);
  const target = ringPoint(waist.ring, 0);
  const found = positions.some(
    (_, i) => i % 3 === 0 && distance(positions.slice(i, i + 3), target) < 1e-6,
  );
  assert.ok(found);
});

test("the mannequin stands on the floor and is as tall as the person", () => {
  const { tubes, height } = buildMannequin(input);
  const ys = tubes.flatMap((t) => triangulate(t).positions.filter((_, i) => i % 3 === 1));

  assert.ok(Math.abs(Math.max(...ys) - height) < 0.1, `top ${Math.max(...ys)}`);
  assert.ok(Math.abs(Math.min(...ys)) < 0.1, `bottom ${Math.min(...ys)}`);
});

test("larger circumferences give a larger body", () => {
  const widest = (waist: number) =>
    Math.max(
      ...triangulate(buildMannequin({ ...input, waist_cm: waist }).tubes[0]).positions.filter(
        (_, i) => i % 3 === 2,
      ),
    );
  assert.ok(widest(130) > widest(70));
});

test("lengths that do not fit the height are reported", () => {
  const { warnings, tubes } = buildMannequin({ ...input, leg_length_cm: 110 });

  assert.equal(warnings.length, 1);
  assert.ok(tubes.every((t) => t.rings.every((r) => r.center.every(Number.isFinite))));
});
