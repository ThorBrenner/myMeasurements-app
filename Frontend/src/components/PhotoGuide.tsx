import { Camera } from "lucide-react";

const TIPS: readonly string[] = [
  "Wear tight clothes, such as shorts or leggings and a fitted top.",
  "Stand against a plain, light wall in even light, with nothing else behind you.",
  "Place the phone upright at hip height, 2.5 to 3 metres away, without tilting it.",
  "Use the main camera (1x), without zoom, portrait mode or filters.",
  "Fit your whole body in the frame, with a little space above the head and below the feet.",
  "Tie up long hair and take off hats, bags and open jackets.",
];

const Figure = ({ view }: { view: "front" | "side" }) => (
  <svg viewBox="0 0 100 180" className="h-44 mx-auto" aria-hidden="true">
    <rect x="1" y="1" width="98" height="178" rx="8" className="fill-gray-50 stroke-gray-300" />
    <g className="fill-none stroke-indigo-500" strokeWidth="7" strokeLinecap="round">
      <circle cx="50" cy="30" r="11" className="fill-indigo-500 stroke-none" />
      {view === "front" ? (
        <path d="M50 47V100M36 54H64M36 54L24 98M64 54L76 98M44 100L39 163M56 100L61 163" />
      ) : (
        <path d="M50 47V100M50 56V102M50 100V163H40" />
      )}
    </g>
  </svg>
);

/** How to take the two photos, shown above the upload fields. */
export const PhotoGuide = () => (
  <div className="bg-white rounded-2xl shadow-xl p-8 border border-gray-100">
    <div className="flex items-center mb-6">
      <Camera className="h-6 w-6 text-indigo-600 mr-3" />
      <h2 className="text-2xl font-semibold text-gray-900">How to take the photos</h2>
    </div>
    <div className="grid md:grid-cols-[1fr_auto_auto] gap-8 items-start">
      <ul className="list-disc ml-5 space-y-2 text-sm text-gray-600">
        {TIPS.map((tip) => (
          <li key={tip}>{tip}</li>
        ))}
      </ul>
      <figure className="text-center max-w-40">
        <Figure view="front" />
        <figcaption className="text-sm text-gray-600 mt-2">
          <strong>Front:</strong> facing the camera, feet at hip width, arms slightly away from the
          body.
        </figcaption>
      </figure>
      <figure className="text-center max-w-40">
        <Figure view="side" />
        <figcaption className="text-sm text-gray-600 mt-2">
          <strong>Side:</strong> left side to the camera, standing straight, arms relaxed.
        </figcaption>
      </figure>
    </div>
  </div>
);
