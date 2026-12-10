import { exportFileName, type MeasurementData, type MeasurementGroup } from "@/lib/measurements";

const WIDTH = 1080;
const MARGIN = 64;
const COLUMNS = 3;
const GAP = 24;
const CARD_HEIGHT = 132;
const GROUPS: MeasurementGroup[] = ["Body", "Circumferences", "Lengths"];
const GROUP_COLORS: Record<MeasurementGroup, [background: string, text: string]> = {
  Body: ["#EEF2FF", "#312E81"],
  Circumferences: ["#F0FDF4", "#14532D"],
  Lengths: ["#FAF5FF", "#581C87"],
};

const font = (size: number, weight = 400) =>
  `${weight} ${size}px system-ui, "Segoe UI", sans-serif`;

/**
 * Draw the analysis as a summary card. No name or e-mail is included, since the
 * image is meant to leave the application.
 * @param data - Analysis to draw.
 * @returns A PNG image.
 * @throws Error when the browser cannot create the image.
 */
export function renderMeasurementsImage(data: MeasurementData): Promise<Blob> {
  const sections = GROUPS.map((group) => ({
    group,
    items: data.items.filter((item) => item.group === group),
  })).filter((section) => section.items.length > 0);

  const headerHeight = 230;
  const bodyHeight = sections.reduce(
    (total, { items }) => total + 70 + Math.ceil(items.length / COLUMNS) * (CARD_HEIGHT + GAP),
    0,
  );

  const canvas = document.createElement("canvas");
  canvas.width = WIDTH;
  canvas.height = headerHeight + bodyHeight + 110;
  const context = canvas.getContext("2d");
  if (!context) return Promise.reject(new Error("This browser cannot create images"));

  context.fillStyle = "#FFFFFF";
  context.fillRect(0, 0, WIDTH, canvas.height);

  const gradient = context.createLinearGradient(0, 0, WIDTH, headerHeight);
  gradient.addColorStop(0, "#4F46E5");
  gradient.addColorStop(1, "#9333EA");
  context.fillStyle = gradient;
  context.fillRect(0, 0, WIDTH, headerHeight);

  context.fillStyle = "#FFFFFF";
  context.font = font(56, 700);
  context.fillText("My body measurements", MARGIN, 118);
  context.font = font(30);
  const date = data.measuredAt?.toLocaleDateString("en-US", { dateStyle: "long" });
  context.fillText(date ? `BodySim AI · ${date}` : "BodySim AI", MARGIN, 172);

  const cardWidth = (WIDTH - 2 * MARGIN - (COLUMNS - 1) * GAP) / COLUMNS;
  let y = headerHeight;
  for (const { group, items } of sections) {
    context.fillStyle = "#111827";
    context.font = font(32, 700);
    context.fillText(group, MARGIN, y + 52);
    y += 70;
    const [background, text] = GROUP_COLORS[group];
    items.forEach((item, index) => {
      const x = MARGIN + (index % COLUMNS) * (cardWidth + GAP);
      const top = y + Math.floor(index / COLUMNS) * (CARD_HEIGHT + GAP);
      context.fillStyle = background;
      context.beginPath();
      context.roundRect(x, top, cardWidth, CARD_HEIGHT, 18);
      context.fill();
      context.fillStyle = "#4B5563";
      context.font = font(26);
      context.fillText(item.label, x + 24, top + 46);
      context.fillStyle = text;
      context.font = font(44, 700);
      context.fillText(`${item.value.toFixed(1)} ${item.unit}`, x + 24, top + 102);
    });
    y += Math.ceil(items.length / COLUMNS) * (CARD_HEIGHT + GAP);
  }

  context.fillStyle = "#6B7280";
  context.font = font(24);
  context.fillText("Estimates from photos, not medical measurements.", MARGIN, y + 62);

  return new Promise((resolve, reject) => {
    canvas.toBlob(
      (blob) => (blob ? resolve(blob) : reject(new Error("Could not create the image"))),
      "image/png",
    );
  });
}

/**
 * Open the system share sheet with the summary image, or download the image
 * where sharing files is not supported.
 * @param data - Analysis to share.
 * @returns `"shared"`, `"downloaded"` or `"cancelled"` by the user.
 */
export async function shareMeasurements(
  data: MeasurementData,
): Promise<"shared" | "downloaded" | "cancelled"> {
  const blob = await renderMeasurementsImage(data);
  const file = new File([blob], exportFileName(data, "png"), { type: "image/png" });

  if (navigator.canShare?.({ files: [file] })) {
    try {
      await navigator.share({ files: [file], title: "My body measurements" });
      return "shared";
    } catch (error) {
      if (error instanceof DOMException && error.name === "AbortError") return "cancelled";
      // Any other refusal falls back to a download.
    }
  }

  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = file.name;
  link.click();
  URL.revokeObjectURL(url);
  return "downloaded";
}
