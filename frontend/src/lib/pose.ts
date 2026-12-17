// Silhouette schématique d'une répétition, calculée à partir des seuls champs du contrat C4 : l'exercice,
// `key_angle_deg` (genou au plus bas pour le squat, bras au plus haut pour l'abduction) et les codes d'erreur C5.
// Ce n'est pas la pose réelle du patient : l'interface l'indique (« silhouette schématique »).
import type { Exercise } from "@/types/contracts";

export type Point = readonly [number, number];
/** Partie du corps surlignée en rose quand un code C5 la concerne. */
export type BodyPart = "hips" | "knees" | "shins" | "feet" | "trunk" | "shoulder" | "arm" | "elbow" | "head";

/** Partie du corps concernée par chaque code des catalogues C5 (squat et abduction du bras). */
export const PART_BY_CODE: Readonly<Record<string, BodyPart>> = {
  SHALLOW_SQUAT: "hips",
  KNEES_INSIDE: "knees",
  KNEES_FORWARD: "shins",
  LIFTED_HEELS: "feet",
  TORSO_TO_SIDE: "trunk",
  LOW_ABDUCTION: "arm",
  ARM_FORWARD: "arm",
  BENT_ARM: "elbow",
  ELEVATED_SHOULDER: "shoulder",
  HEAD_TO_SIDE: "head",
};

/** Angle dessiné quand `key_angle_deg` est absent (null autorisé par C4) : position typique de l'exercice. */
export const DEFAULT_ANGLE: Readonly<Record<Exercise, number>> = { squat: 100, arm_abduction: 150 };
/** Position de repos (début et fin du geste), pour l'animation « Revoir le geste ». */
export const REST_ANGLE: Readonly<Record<Exercise, number>> = { squat: 172, arm_abduction: 10 };

export interface Segment {
  from: Point;
  to: Point;
  part?: BodyPart;
}

export interface Pose {
  segments: Segment[];
  head: Point;
  joints: Point[];
  /** Centre du halo rose de chaque partie signalée. */
  anchors: Partial<Record<BodyPart, Point>>;
  ground: readonly [number, number];
}

const rad = (d: number) => (d * Math.PI) / 180;
// Arrondi au centième : même rendu côté serveur et navigateur
const r2 = (v: number) => Math.round(v * 100) / 100;
const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v));
const step = (p: Point, length: number, deg: number): Point => [
  r2(p[0] + length * Math.sin(rad(deg))),
  r2(p[1] - length * Math.cos(rad(deg))),
];

/** Squat de profil ; `knee` = angle du genou (180 = jambe tendue). */
function squat(knee: number, codes: ReadonlySet<string>): Pose {
  const theta = clamp(knee, 70, 178);
  const depth = clamp((165 - theta) / 75, 0, 1);
  const lift = codes.has("LIFTED_HEELS") ? 4.5 * depth : 0;
  const toe: Point = [38, 95];
  const heel: Point = [23, 95 - lift];
  const ankle: Point = [26.5, 91 - lift];
  const shin = (180 - theta) * 0.42 * (codes.has("KNEES_FORWARD") ? 1.5 : 1);
  const thigh = 180 - theta - shin;
  const kneePt = step(ankle, 24, shin);
  const hip = step(kneePt, 24, -thigh);
  const lean = thigh * 0.55 + (codes.has("TORSO_TO_SIDE") ? 12 * depth : 0);
  const shoulder = step(hip, 27, lean);
  const head = step(shoulder, 10, lean);
  const reach = 12 + 74 * depth;
  const elbow = step(shoulder, 13, 180 - reach);
  const wrist = step(elbow, 12, 172 - reach);
  return {
    segments: [
      { from: heel, to: toe, part: "feet" },
      { from: heel, to: ankle, part: "feet" },
      { from: ankle, to: kneePt, part: codes.has("KNEES_FORWARD") ? "shins" : "knees" },
      { from: kneePt, to: hip, part: codes.has("SHALLOW_SQUAT") ? "hips" : "knees" },
      { from: hip, to: shoulder, part: "trunk" },
      { from: shoulder, to: elbow },
      { from: elbow, to: wrist },
    ],
    head,
    joints: [ankle, kneePt, hip, shoulder, elbow],
    anchors: { knees: kneePt, shins: kneePt, hips: hip, trunk: shoulder, feet: heel, head },
    ground: [10, 62],
  };
}

/** Abduction du bras droit, de face ; `elevation` = angle bras / tronc (0 = bras le long du corps). */
function armAbduction(elevation: number, codes: ReadonlySet<string>): Pose {
  const beta = clamp(elevation, 0, 175);
  const p = clamp((beta - 12) / 138, 0, 1);
  const pelvis: Point = [36, 58];
  const neck = step(pelvis, 33, 0);
  const shrug = codes.has("ELEVATED_SHOULDER") ? 3.5 * p : 0;
  const tilt = codes.has("HEAD_TO_SIDE") ? 14 : 0;
  const left: Point = [neck[0] - 9, neck[1] + 2];
  const right: Point = [neck[0] + 9, neck[1] + 2 - shrug];
  const head = step(neck, 10, -tilt);
  const leftElbow = step(left, 15, 182);
  const leftWrist = step(leftElbow, 14, 181);
  // Bras vers l'avant : vu de face, le bras paraît plus court
  const reach = codes.has("ARM_FORWARD") ? 0.75 : 1;
  const elbow = step(right, 14 * reach, 180 - beta);
  const bend = codes.has("BENT_ARM") ? 42 * p : 0;
  const wrist = step(elbow, 13 * reach, 180 - beta - bend);
  const armPart: BodyPart = codes.has("BENT_ARM") ? "elbow" : "arm";
  return {
    segments: [
      { from: [32, 58], to: [30.5, 95] },
      { from: [40, 58], to: [41.5, 95] },
      { from: [26, 95], to: [30.5, 95] },
      { from: [41.5, 95], to: [46, 95] },
      { from: [32, 58], to: [40, 58] },
      { from: pelvis, to: neck, part: "trunk" },
      { from: left, to: right, part: "shoulder" },
      { from: left, to: leftElbow },
      { from: leftElbow, to: leftWrist },
      { from: right, to: elbow, part: armPart },
      { from: elbow, to: wrist, part: armPart },
    ],
    head,
    joints: [right, elbow, left],
    anchors: { trunk: neck, shoulder: right, arm: wrist, elbow, head },
    ground: [18, 54],
  };
}

export function poseFor(exercise: Exercise, angle: number | null | undefined, codes: readonly string[] = []): Pose {
  const set = new Set(codes);
  const value = angle ?? DEFAULT_ANGLE[exercise];
  return exercise === "squat" ? squat(value, set) : armAbduction(value, set);
}

/** Parties du corps à surligner pour une liste de codes C5 (codes inconnus ignorés). */
export function flaggedParts(codes: readonly string[]): Set<BodyPart> {
  const parts = new Set<BodyPart>();
  for (const code of codes) {
    const part = PART_BY_CODE[code];
    if (part) parts.add(part);
  }
  return parts;
}
