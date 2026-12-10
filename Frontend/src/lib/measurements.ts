/** Measurement catalogue shared by the dashboard, the spreadsheet and the shared image. */

export type MeasurementGroup = "Body" | "Circumferences" | "Lengths";

export interface MeasurementDefinition {
  /** Field name in the API response. */
  field: string;
  label: string;
  unit: "cm" | "kg";
  group: MeasurementGroup;
}

/** Every measurement the API returns, in display order. */
export const MEASUREMENTS: readonly MeasurementDefinition[] = [
  { field: "height_cm", label: "Height", unit: "cm", group: "Body" },
  { field: "weight_kg", label: "Weight", unit: "kg", group: "Body" },
  { field: "chest_cm", label: "Chest", unit: "cm", group: "Circumferences" },
  { field: "waist_cm", label: "Waist", unit: "cm", group: "Circumferences" },
  { field: "hip_cm", label: "Hips", unit: "cm", group: "Circumferences" },
  { field: "thigh_cm", label: "Thigh", unit: "cm", group: "Circumferences" },
  { field: "calf_cm", label: "Calf", unit: "cm", group: "Circumferences" },
  { field: "ankle_cm", label: "Ankle", unit: "cm", group: "Circumferences" },
  { field: "bicep_cm", label: "Bicep", unit: "cm", group: "Circumferences" },
  { field: "forearm_cm", label: "Forearm", unit: "cm", group: "Circumferences" },
  { field: "wrist_cm", label: "Wrist", unit: "cm", group: "Circumferences" },
  { field: "shoulder_breadth_cm", label: "Shoulder Width", unit: "cm", group: "Lengths" },
  { field: "arm_length_cm", label: "Arm Length", unit: "cm", group: "Lengths" },
  { field: "leg_length_cm", label: "Leg Length", unit: "cm", group: "Lengths" },
  { field: "shoulder_to_crotch_cm", label: "Shoulder to Crotch", unit: "cm", group: "Lengths" },
];

/** One analysis, reduced to the values that exist. */
export interface MeasurementData {
  items: (MeasurementDefinition & { value: number })[];
  /** Date of the analysis, absent when the API sent none. */
  measuredAt?: Date;
}

/**
 * Parse an API timestamp, which is UTC but carries no zone suffix.
 * @param timestamp - ISO date and time from the API.
 * @returns The corresponding instant.
 */
export function parseApiDate(timestamp: string): Date {
  const hasZone = /(Z|[+-]\d\d:\d\d)$/.test(timestamp);
  return new Date(hasZone ? timestamp : `${timestamp}Z`);
}

/**
 * Convert an API measurement into ordered, labelled values.
 * @param raw - Measurement object returned by the API.
 * @returns The numeric measurements and the analysis date.
 */
export function toMeasurementData(raw: object): MeasurementData {
  const record = raw as Record<string, unknown>;
  const items = MEASUREMENTS.flatMap((definition) => {
    const value = record[definition.field];
    return typeof value === "number" ? [{ ...definition, value }] : [];
  });
  const timestamp = record.timestamp;
  return {
    items,
    measuredAt: typeof timestamp === "string" ? parseApiDate(timestamp) : undefined,
  };
}

/**
 * File name for a download, dated with the analysis day.
 * @param data - Analysis being exported.
 * @param extension - File extension without the dot.
 * @returns For example `measurements-2026-12-10.xlsx`.
 */
export function exportFileName(data: MeasurementData, extension: string): string {
  const day = (data.measuredAt ?? new Date()).toLocaleDateString("sv-SE");
  return `measurements-${day}.${extension}`;
}
