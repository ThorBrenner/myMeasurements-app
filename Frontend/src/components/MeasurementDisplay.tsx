import { API_URL } from "@/lib/api";
import { useEffect, useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Ruler, Scale } from "lucide-react";
import { toast } from "sonner";
import { parseApiDate, toMeasurementData, type MeasurementData } from "@/lib/measurements";

const getMeasurementColor = (index: number): string => {
  const colors = [
    "bg-blue-50 text-blue-900",
    "bg-green-50 text-green-900",
    "bg-purple-50 text-purple-900",
    "bg-orange-50 text-orange-900",
    "bg-pink-50 text-pink-900",
    "bg-indigo-50 text-indigo-900",
    "bg-teal-50 text-teal-900",
    "bg-red-50 text-red-900",
    "bg-yellow-50 text-yellow-900",
    "bg-cyan-50 text-cyan-900",
    "bg-emerald-50 text-emerald-900",
    "bg-violet-50 text-violet-900",
    "bg-rose-50 text-rose-900",
    "bg-amber-50 text-amber-900",
  ];
  return colors[index % colors.length];
};

/** A measurement row as returned by the API (numeric fields may be null). */
type RawMeasurement = { timestamp: string } & Record<string, string | number | null>;

interface MeasurementDisplayProps {
  /** Analysis to show; the latest saved one is fetched when absent. */
  measurements?: object;
  /** Receives the analysis being shown, so the page can export it. */
  onData?: (data: MeasurementData) => void;
}

export const MeasurementDisplay = ({
  measurements: propMeasurements,
  onData,
}: MeasurementDisplayProps) => {
  const [data, setData] = useState<MeasurementData | null>(null);
  const [isLoading, setIsLoading] = useState(!propMeasurements);

  useEffect(() => {
    if (propMeasurements) {
      setData(toMeasurementData(propMeasurements));
      setIsLoading(false);
    } else {
      fetchLatestMeasurement();
    }
  }, [propMeasurements]);

  useEffect(() => {
    if (data) onData?.(data);
  }, [data, onData]);

  const fetchLatestMeasurement = async () => {
    try {
      const token = localStorage.getItem("token");
      if (!token) throw new Error("No token found");

      const response = await fetch(`${API_URL}/measurements/`, {
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
      });

      if (!response.ok) throw new Error("Failed to fetch measurements");

      const rows: RawMeasurement[] = await response.json();
      if (rows.length === 0) return;
      const latest = rows.reduce((a, b) =>
        parseApiDate(a.timestamp) > parseApiDate(b.timestamp) ? a : b,
      );
      setData(toMeasurementData(latest));
    } catch (e) {
      console.error(e);
      toast.error("Error loading measurements");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Latest Body Measurements</CardTitle>
        <CardDescription>
          {data?.measuredAt
            ? `Measured on ${data.measuredAt.toLocaleDateString()}`
            : "Showing your most recent measurements"}
        </CardDescription>
      </CardHeader>
      <CardContent>
        {isLoading ? (
          <div className="text-center py-8">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600 mx-auto"></div>
            <p className="mt-2 text-gray-600">Loading measurements...</p>
          </div>
        ) : data && data.items.length > 0 ? (
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-4">
            {data.items.map((item, index) => (
              <div
                key={item.field}
                className={`text-center p-3 rounded-lg ${getMeasurementColor(index)}`}
              >
                {item.field === "height_cm" && <Ruler className="h-5 w-5 mx-auto mb-1" />}
                {item.field === "weight_kg" && <Scale className="h-5 w-5 mx-auto mb-1" />}
                <p className="text-sm text-gray-600">{item.label}</p>
                <div className="text-lg font-semibold">
                  {item.value} {item.unit}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-8">
            <p className="text-gray-500">No measurements found.</p>
          </div>
        )}
      </CardContent>
    </Card>
  );
};
