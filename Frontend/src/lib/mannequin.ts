/**
 * Parametric mannequin built from one analysis.
 *
 * Pure geometry, independent of the rendering library. Every circumference of
 * the analysis becomes a cross-section with exactly that perimeter, and the
 * lengths set the distances between the sections. What the analysis does not
 * measure (head, neck, hands, feet, depth of each section, joint positions) is
 * filled in with fixed proportions, so the result is a mannequin and not a
 * likeness of the person.
 *
 * Units are centimetres; y points up from the floor, x to the person's left and
 * z to the front.
 */

export type Point = [number, number, number];

/** Elliptical cross-section of a body part. */
export interface Ring {
  center: Point;
  /** Half width, along `u`. */
  a: number;
  /** Half depth, along `v`. */
  b: number;
  u: Point;
  v: Point;
}

/** A body part: a surface lofted through its rings. */
export interface Tube {
  name: string;
  rings: Ring[];
}

/** Where a measurement sits on the body, for highlighting. */
export type Marker =
  { field: string; kind: "ring"; ring: Ring } | { field: string; kind: "line"; points: Point[] };

export interface Mannequin {
  tubes: Tube[];
  markers: Marker[];
  height: number;
  /** Notes on values that could not be honoured together. */
  warnings: string[];
}

export const REQUIRED_FIELDS = [
  "height_cm",
  "chest_cm",
  "waist_cm",
  "hip_cm",
  "thigh_cm",
  "calf_cm",
  "ankle_cm",
  "bicep_cm",
  "forearm_cm",
  "wrist_cm",
  "shoulder_breadth_cm",
  "arm_length_cm",
  "leg_length_cm",
  "shoulder_to_crotch_cm",
] as const;

export type MannequinInput = Record<(typeof REQUIRED_FIELDS)[number], number>;

/** Depth divided by width of each section (not measured). */
const DEPTH = { chest: 0.72, waist: 0.76, hip: 0.74, limb: 0.95, wrist: 0.7 };
const X: Point = [1, 0, 0];
const Z: Point = [0, 0, 1];
/** Smallest share of the height left for neck and head. */
const MIN_HEAD_SHARE = 0.12;

/**
 * Perimeter of an ellipse (Ramanujan's approximation).
 * @param a - Half width.
 * @param b - Half depth.
 * @returns Perimeter in the unit of the axes.
 */
export function ellipsePerimeter(a: number, b: number): number {
  const h = ((a - b) / (a + b)) ** 2;
  return Math.PI * (a + b) * (1 + (3 * h) / (10 + Math.sqrt(4 - 3 * h)));
}

/** Half axes of the ellipse with the given perimeter and depth ratio. */
function section(perimeter: number, depth: number): { a: number; b: number } {
  const a = perimeter / ellipsePerimeter(1, depth);
  return { a, b: a * depth };
}

const ring = (center: Point, size: { a: number; b: number }, u: Point = X): Ring => ({
  center,
  ...size,
  u,
  v: Z,
});

const mix = (from: number, to: number, t: number) => from + (to - from) * t;

/** Ellipsoid approximated by rings, used for head, hands and feet. */
function ellipsoid(name: string, center: Point, rx: number, ry: number, rz: number): Tube {
  const steps = 12;
  const rings = Array.from({ length: steps + 1 }, (_, i) => {
    const angle = Math.PI * (i / steps) - Math.PI / 2;
    const scale = Math.max(Math.cos(angle), 0.02);
    return ring([center[0], center[1] + ry * Math.sin(angle), center[2]], {
      a: rx * scale,
      b: rz * scale,
    });
  });
  return { name, rings };
}

/**
 * Build the mannequin for one analysis.
 * @param input - All the fields in `REQUIRED_FIELDS`, in centimetres.
 * @returns Body parts, measurement markers and consistency warnings.
 */
export function buildMannequin(input: MannequinInput): Mannequin {
  const height = input.height_cm;
  const warnings: string[] = [];
  const crotchY = input.leg_length_cm;
  let torso = input.shoulder_to_crotch_cm;
  const highestShoulder = height * (1 - MIN_HEAD_SHARE);
  if (crotchY + torso > highestShoulder) {
    torso = highestShoulder - crotchY;
    warnings.push(
      "Leg length plus shoulder-to-crotch leaves no room for the head at this height, so the torso is drawn shorter.",
    );
  }
  const shoulderY = crotchY + torso;
  const halfShoulders = input.shoulder_breadth_cm / 2;

  const chest = section(input.chest_cm, DEPTH.chest);
  const waist = section(input.waist_cm, DEPTH.waist);
  const hip = section(input.hip_cm, DEPTH.hip);
  const thigh = section(input.thigh_cm, DEPTH.limb);
  const calf = section(input.calf_cm, DEPTH.limb);
  const ankle = section(input.ankle_cm, DEPTH.limb);
  const bicep = section(input.bicep_cm, DEPTH.limb);
  const forearm = section(input.forearm_cm, DEPTH.limb);
  const wrist = section(input.wrist_cm, DEPTH.wrist);
  const neck = section(input.chest_cm * 0.38, 0.95);

  const hipRing = ring([0, crotchY + torso * 0.14, 0], hip);
  const waistRing = ring([0, crotchY + torso * 0.42, 0], waist);
  const chestRing = ring([0, crotchY + torso * 0.72, 0], chest);
  const shoulderRing = ring([0, shoulderY, 0], { a: halfShoulders, b: chest.b * 0.62 });
  const headHeight = Math.min((height - shoulderY) * 0.78, height * 0.135);
  const headBase = height - headHeight;

  const tubes: Tube[] = [
    {
      name: "torso",
      rings: [
        ring([0, crotchY - 1, 0], { a: hip.a * 0.62, b: hip.b * 0.7 }),
        hipRing,
        waistRing,
        chestRing,
        shoulderRing,
        // Slope from the shoulders up to the neck.
        ring([0, shoulderY + (headBase - shoulderY) * 0.5, 0], {
          a: mix(neck.a, halfShoulders, 0.4),
          b: chest.b * 0.48,
        }),
        ring([0, shoulderY + (headBase - shoulderY) * 0.85, 0], neck),
        ring([0, headBase + headHeight * 0.15, 0], neck),
      ],
    },
    ellipsoid(
      "head",
      [0, height - headHeight / 2, 0],
      headHeight * 0.36,
      headHeight / 2,
      headHeight * 0.42,
    ),
  ];

  const thighY = crotchY * 0.93;
  const calfY = crotchY * 0.38;
  const ankleY = crotchY * 0.09;
  const kneeSize = { a: mix(calf.a, thigh.a, 0.2), b: mix(calf.b, thigh.b, 0.2) };
  const markers: Marker[] = [
    { field: "chest_cm", kind: "ring", ring: chestRing },
    { field: "waist_cm", kind: "ring", ring: waistRing },
    { field: "hip_cm", kind: "ring", ring: hipRing },
  ];

  // Arms hang away from the body by the angle needed to clear the hips.
  const armTop = Math.max(halfShoulders - bicep.a, bicep.a);
  const clearance = hip.a + wrist.a + 4 - armTop;
  const sine = Math.min(Math.max(clearance / input.arm_length_cm, 0.14), 0.5);
  const cosine = Math.sqrt(1 - sine * sine);

  for (const side of [1, -1]) {
    const legX = side * thigh.a * 1.02;
    const footX = side * Math.max(thigh.a * 0.9, ankle.a + 2);
    const at = (y: number): Point => [mix(footX, legX, y / crotchY), y, 0];
    const thighRing = ring(at(thighY), thigh);
    const calfRing = ring(at(calfY), calf);
    const ankleRing = ring(at(ankleY), ankle);
    const label = side > 0 ? "left" : "right";
    tubes.push(
      {
        name: `${label} leg`,
        rings: [
          ring(at(crotchY + torso * 0.12), { a: thigh.a * 0.92, b: thigh.b * 0.92 }),
          thighRing,
          ring(at(crotchY * 0.55), kneeSize),
          calfRing,
          ankleRing,
          ring(at(crotchY * 0.03), ankle),
        ],
      },
      ellipsoid(`${label} foot`, [footX, 2.6, height * 0.035], ankle.a * 1.15, 2.6, height * 0.07),
    );

    const axisU: Point = [cosine, side * sine, 0];
    const top: Point = [side * armTop, shoulderY - bicep.a * 0.6, 0];
    const along = (d: number): Point => [top[0] + side * sine * d, top[1] - cosine * d, 0];
    const length = input.arm_length_cm;
    const bicepRing = ring(along(length * 0.27), bicep, axisU);
    const forearmRing = ring(along(length * 0.66), forearm, axisU);
    const wristRing = ring(along(length), wrist, axisU);
    tubes.push(
      {
        name: `${label} arm`,
        rings: [
          ring(along(0), { a: bicep.a * 0.95, b: bicep.b * 0.95 }, axisU),
          bicepRing,
          ring(along(length * 0.52), { a: forearm.a * 0.95, b: forearm.b * 0.95 }, axisU),
          forearmRing,
          wristRing,
        ],
      },
      ellipsoid(`${label} hand`, along(length + height * 0.045), wrist.a, height * 0.05, wrist.b),
    );

    // Limb markers are drawn on one side only, so each measurement shows once.
    if (side > 0) {
      const beside = halfShoulders + bicep.a + 6;
      markers.push(
        { field: "thigh_cm", kind: "ring", ring: thighRing },
        { field: "calf_cm", kind: "ring", ring: calfRing },
        { field: "ankle_cm", kind: "ring", ring: ankleRing },
        { field: "bicep_cm", kind: "ring", ring: bicepRing },
        { field: "forearm_cm", kind: "ring", ring: forearmRing },
        { field: "wrist_cm", kind: "ring", ring: wristRing },
        { field: "arm_length_cm", kind: "line", points: [along(0), along(length)] },
        {
          field: "leg_length_cm",
          kind: "line",
          points: [
            [0, 0, hip.b + 2],
            [0, crotchY, hip.b + 2],
          ],
        },
        {
          field: "shoulder_to_crotch_cm",
          kind: "line",
          points: [
            [-halfShoulders * 0.55, crotchY, chest.b + 2],
            [-halfShoulders * 0.55, shoulderY, chest.b + 2],
          ],
        },
        {
          field: "shoulder_breadth_cm",
          kind: "line",
          points: [
            [-halfShoulders, shoulderY, -chest.b - 2],
            [halfShoulders, shoulderY, -chest.b - 2],
          ],
        },
        {
          field: "height_cm",
          kind: "line",
          points: [
            [beside + 8, 0, 0],
            [beside + 8, height, 0],
          ],
        },
      );
    }
  }

  return { tubes, markers, height, warnings };
}

/**
 * Point of a ring at a given angle.
 * @param r - Ring.
 * @param angle - Radians, 0 on the `u` axis and a quarter turn on `v`.
 * @param grow - Extra radius, used to draw markers above the surface.
 * @returns Coordinates in centimetres.
 */
export function ringPoint(r: Ring, angle: number, grow = 0): Point {
  const x = (r.a + grow) * Math.cos(angle);
  const y = (r.b + grow) * Math.sin(angle);
  return [0, 1, 2].map((i) => r.center[i] + r.u[i] * x + r.v[i] * y) as Point;
}

/** Catmull-Rom interpolation, which passes through `p1` and `p2`. */
function spline(p0: number, p1: number, p2: number, p3: number, t: number): number {
  return (
    0.5 *
    (2 * p1 +
      (p2 - p0) * t +
      (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t +
      (3 * p1 - p0 - 3 * p2 + p3) * t * t * t)
  );
}

/**
 * Triangulate a tube into a closed surface.
 * @param tube - Body part with at least two rings.
 * @param radial - Points around each section.
 * @param between - Interpolated sections between two rings.
 * @returns Flat vertex coordinates and triangle indices.
 */
export function triangulate(
  tube: Tube,
  radial = 48,
  between = 8,
): { positions: number[]; indices: number[] } {
  const { rings } = tube;
  const sections: Ring[] = [];
  for (let i = 0; i < rings.length - 1; i++) {
    const [p0, p1, p2, p3] = [i - 1, i, i + 1, i + 2].map(
      (j) => rings[Math.min(Math.max(j, 0), rings.length - 1)],
    );
    for (let s = 0; s < between; s++) {
      const t = s / between;
      const value = (read: (r: Ring) => number) =>
        spline(read(p0), read(p1), read(p2), read(p3), t);
      sections.push({
        center: [0, 1, 2].map((k) => value((r) => r.center[k])) as Point,
        a: Math.max(
          value((r) => r.a),
          0.05,
        ),
        b: Math.max(
          value((r) => r.b),
          0.05,
        ),
        u: p1.u,
        v: p1.v,
      });
    }
  }
  sections.push(rings[rings.length - 1]);

  const positions: number[] = [];
  for (const s of sections) {
    for (let k = 0; k < radial; k++) positions.push(...ringPoint(s, (2 * Math.PI * k) / radial));
  }
  const first = positions.length / 3;
  positions.push(...sections[0].center, ...sections[sections.length - 1].center);

  const indices: number[] = [];
  const upward = sections[sections.length - 1].center[1] > sections[0].center[1];
  const face = (a: number, b: number, c: number) =>
    indices.push(...(upward ? [a, b, c] : [a, c, b]));
  for (let i = 0; i < sections.length - 1; i++) {
    for (let k = 0; k < radial; k++) {
      const a = i * radial + k;
      const b = i * radial + ((k + 1) % radial);
      face(a, a + radial, b);
      face(b, a + radial, b + radial);
    }
  }
  const last = (sections.length - 1) * radial;
  for (let k = 0; k < radial; k++) {
    face(first, k, (k + 1) % radial);
    face(first + 1, last + ((k + 1) % radial), last + k);
  }
  return { positions, indices };
}
