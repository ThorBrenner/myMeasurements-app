import { apiRequest, getErrorMessage } from "@/lib/api";
import { parseApiDate } from "@/lib/measurements";
import { toast } from "sonner";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Link, Navigate } from "react-router-dom";
import { User, ArrowRight, Mail, Activity, BarChart3, Settings, LogOut } from "lucide-react";
import { useAuth } from "@/components/AuthContext";
import { DeleteAccountDialog } from "@/components/DeleteAccountDialog";

const Profile = () => {
  const { user, logout, isLoading, withdrawPhotoConsent } = useAuth();

  const [totalAnalyses, setTotalAnalyses] = useState<number>(0);
  const [lastAnalysis, setLastAnalysis] = useState<string>("");

  const handleLogout = () => {
    logout();
  };

  const formatDate = (dateString: string) => {
    return parseApiDate(dateString).toLocaleDateString("en-US", {
      year: "numeric",
      month: "long",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  useEffect(() => {
    const fetchMeasurements = async () => {
      try {
        const data = await apiRequest<{ timestamp: string }[]>("/measurements/");
        setTotalAnalyses(data.length);
        if (data.length > 0) {
          setLastAnalysis(formatDate(data[0].timestamp)); // mais recente
        }
      } catch (error) {
        console.error("Erro ao buscar medições:", error);
      }
    };

    fetchMeasurements();
  }, []);

  const handleWithdraw = async () => {
    try {
      await withdrawPhotoConsent();
      toast.success("Consent withdrawn");
    } catch (error) {
      toast.error(getErrorMessage(error));
    }
  };

  if (isLoading) return null;
  if (!user) return <Navigate to="/login" replace />;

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
            <Button variant="outline" onClick={handleLogout}>
              <Link to="/" className="text-gray-700 hover:text-indigo-600 transition-colors">
                Logout
              </Link>
              <LogOut className="mr-2 h-4 w-4" />
            </Button>
          </div>
        </nav>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        {/* Profile Header */}
        <div className="text-center mb-12">
          <div className="relative inline-block mb-6">
            <div className="w-32 h-32 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-full flex items-center justify-center mx-auto shadow-lg">
              <User className="h-16 w-16 text-white" />
            </div>
            <div className="absolute -bottom-2 -right-2 bg-green-500 w-8 h-8 rounded-full flex items-center justify-center">
              <div className="w-3 h-3 bg-white rounded-full"></div>
            </div>
          </div>
          <h2 className="text-4xl font-bold text-gray-900 mb-2">{user.name}</h2>
          <p className="text-xl text-gray-600 mb-6">BodySim AI User</p>

          <Link to="/dashboard">
            <Button
              size="lg"
              className="bg-indigo-600 hover:bg-indigo-700 text-lg px-8 py-3 shadow-lg hover:shadow-xl transition-all"
            >
              View Dashboard <ArrowRight className="ml-2 h-5 w-5" />
            </Button>
          </Link>
        </div>

        {/* Profile Content Grid */}
        <div className="grid lg:grid-cols-3 gap-8">
          {/* Personal Information */}
          <div className="lg:col-span-2 space-y-6">
            <Card className="shadow-lg hover:shadow-xl transition-shadow">
              <CardHeader>
                <CardTitle className="flex items-center">
                  <User className="mr-2 h-5 w-5 text-indigo-600" />
                  Personal Information
                </CardTitle>
                <CardDescription>Your account details</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center p-4 bg-gray-50 rounded-lg">
                  <Mail className="h-5 w-5 text-gray-500 mr-3" />
                  <div>
                    <p className="text-sm text-gray-600">Email</p>
                    <p className="font-medium text-gray-900">{user.email}</p>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="shadow-lg hover:shadow-xl transition-shadow">
              <CardHeader>
                <CardTitle className="flex items-center">
                  <Settings className="mr-2 h-5 w-5 text-indigo-600" />
                  Account Actions
                </CardTitle>
                <CardDescription>Photo consent and account deletion</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="mb-4 p-4 bg-gray-50 rounded-lg">
                  <p className="text-sm text-gray-600 mb-2">
                    {user.has_photo_consent
                      ? "You agreed to the processing of your photos."
                      : "You have not agreed to photo processing. It is asked before the next analysis."}
                  </p>
                  {user.has_photo_consent && (
                    <Button variant="outline" size="sm" onClick={handleWithdraw}>
                      Withdraw consent
                    </Button>
                  )}
                </div>
                <DeleteAccountDialog />
              </CardContent>
            </Card>
          </div>

          {/* Statistics Sidebar */}
          <div className="space-y-6">
            <Card className="shadow-lg hover:shadow-xl transition-shadow">
              <CardHeader>
                <CardTitle className="text-center">Account Statistics</CardTitle>
                <CardDescription className="text-center">Your BodySim AI activity</CardDescription>
              </CardHeader>
              <CardContent className="space-y-6">
                <div className="text-center p-4 bg-blue-50 rounded-lg">
                  <div className="text-sm text-blue-700">Total Analyses</div>
                  <div className="text-3xl font-bold text-blue-600 mb-1">{totalAnalyses}</div>
                </div>
                <div className="text-center p-4 bg-blue-50 rounded-lg">
                  <div className="text-sm text-blue-700">Last Analysis</div>
                  <div className="text-lg font-semibold text-blue-600 mb-1">
                    {lastAnalysis || "N/A"}
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="shadow-lg hover:shadow-xl transition-shadow">
              <CardHeader>
                <CardTitle className="text-center">Quick Actions</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <Link to="/history" className="block">
                  <Button variant="outline" className="w-full">
                    <BarChart3 className="mr-2 h-4 w-4" />
                    View Results
                  </Button>
                </Link>
                <Link to="/upload" className="block">
                  <Button variant="outline" className="w-full">
                    <Activity className="mr-2 h-4 w-4" />
                    New Analysis
                  </Button>
                </Link>
              </CardContent>
            </Card>
          </div>
        </div>
      </main>
    </div>
  );
};

export default Profile;
