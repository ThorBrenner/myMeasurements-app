import type { Row } from "write-excel-file/browser";
import { exportFileName, type MeasurementData } from "@/lib/measurements";

const HEADER = { fontWeight: "bold", backgroundColor: "#4F46E5", textColor: "#FFFFFF" } as const;

/**
 * Lay out one analysis as spreadsheet rows, grouped by kind of measurement.
 * @param data - Analysis to export.
 * @returns Title, date, a header and one row per measurement.
 */
export function buildRows(data: MeasurementData): Row[] {
  const rows: Row[] = [
    [{ value: "Body measurements", fontWeight: "bold", fontSize: 16 }],
    [{ value: "Date" }, data.measuredAt ? { value: data.measuredAt, format: "yyyy-mm-dd" } : null],
    [],
    [
      { value: "Category", ...HEADER },
      { value: "Measurement", ...HEADER },
      { value: "Value", ...HEADER, align: "right" },
      { value: "Unit", ...HEADER },
    ],
  ];
  for (const item of data.items) {
    rows.push([item.group, item.label, { value: item.value, format: "0.0" }, item.unit]);
  }
  rows.push([], [{ value: "Values are estimates from photos, not medical measurements." }]);
  return rows;
}

/**
 * Download the analysis as an `.xlsx` file.
 * @param data - Analysis to export.
 */
export async function downloadSpreadsheet(data: MeasurementData): Promise<void> {
  // Loaded on demand to keep the library out of the initial bundle.
  const { default: writeXlsxFile } = await import("write-excel-file/browser");
  await writeXlsxFile(buildRows(data), {
    sheet: "Measurements",
    columns: [{ width: 18 }, { width: 22 }, { width: 10 }, { width: 8 }],
  }).toFile(exportFileName(data, "xlsx"));
}
