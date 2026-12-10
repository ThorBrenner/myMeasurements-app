import { lazy, Suspense, useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Link, useLocation } from "react-router-dom";
import { User, Download, Share } from "lucide-react";
import { MeasurementDisplay } from "@/components/MeasurementDisplay";
import { getErrorMessage } from "@/lib/api";
import type { MeasurementData } from "@/lib/measurements";
import { shareMeasurements } from "@/lib/shareImage";
import { downloadSpreadsheet } from "@/lib/spreadsheet";

// Loaded on demand: the 3D library is large and only this page needs it.
const BodyViewer3D = lazy(() =>
  import("@/components/BodyViewer3D").then((module) => ({ default: module.BodyViewer3D })),
);

const Dashboard = () => {
  const { state } = useLocation();
  const measurements = state?.measurements;
  const [data, setData] = useState<MeasurementData | null>(null);
  const hasData = !!data && data.items.length > 0;

  const handleShare = async () => {
    if (!data) return;
    try {
      if ((await shareMeasurements(data)) === "downloaded") toast.success("Image downloaded");
    } catch (error) {
      toast.error(getErrorMessage(error));
    }
  };

  const handleExport = async () => {
    if (!data) return;
    try {
      await downloadSpreadsheet(data);
    } catch (error) {
      toast.error(getErrorMessage(error));
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      {/* Header */}
      <header className="bg-white shadow-sm">
        <nav className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-6">
            <div className="flex items-center">
              <User className="h-8 w-8 text-indigo-600 mr-2" />
              <h1 className="text-2xl font-bold text-gray-900">BodySim AI</h1>
            </div>
            <div className="hidden md:flex space-x-8">
              <Link to="/" className="text-gray-700 hover:text-indigo-600 transition-colors">
                Home
              </Link>
              <Link to="/upload" className="text-gray-700 hover:text-indigo-600 transition-colors">
                Upload
              </Link>
              <Link to="/history" className="text-gray-700 hover:text-indigo-600 transition-colors">
                History
              </Link>
              <Link to="/privacy" className="text-gray-700 hover:text-indigo-600 transition-colors">
                Privacy
              </Link>
            </div>
            <Link to="/profile">
              <Button className="bg-indigo-600 hover:bg-indigo-700">
                <User className="mr-2 h-4 w-4" />
                My Profile
              </Button>
            </Link>
          </div>
        </nav>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <div className="mb-8 flex justify-between items-center">
          <div>
            <h2 className="text-3xl font-bold text-gray-900 mb-2">Your Body Analysis</h2>
            <p className="text-gray-600">AI-generated measurements from your uploaded photos</p>
          </div>
          <div className="flex space-x-3">
            <Button variant="outline" onClick={handleShare} disabled={!hasData}>
              <Share className="mr-2 h-4 w-4" />
              Share
            </Button>
            <Button variant="outline" onClick={handleExport} disabled={!hasData}>
              <Download className="mr-2 h-4 w-4" />
              Export
            </Button>
          </div>
        </div>

        {/* Measurements Panel */}
        <div className="mt-12">
          <MeasurementDisplay measurements={measurements} onData={setData} />
        </div>

        {data && data.items.length > 0 && (
          <div className="mt-12">
            <Suspense fallback={<p className="text-center text-gray-600">Loading 3D model...</p>}>
              <BodyViewer3D data={data} />
            </Suspense>
          </div>
        )}
      </main>
    </div>
  );
};

export default Dashboard;
