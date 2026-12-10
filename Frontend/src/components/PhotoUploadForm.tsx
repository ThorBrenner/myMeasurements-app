import { apiRequest, getErrorMessage } from "@/lib/api";
import { CONSENT_DETAILS, CONSENT_STATEMENT } from "@/lib/consent";
import { PhotoGuide } from "@/components/PhotoGuide";
import { PhotoPreview } from "@/components/PhotoPreview";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Upload, Image as ImageIcon, User, Scale, Ruler, Calendar, Users } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { useAuth } from "@/components/AuthContext";

// Keep in sync with HEIGHT_RANGE_CM / WEIGHT_RANGE_KG in Backend/app/routers/measurements.py.
const HEIGHT_RANGE_CM = [100, 250] as const;
const WEIGHT_RANGE_KG = [25, 400] as const;
const MIN_AGE = 18;
// Keep in sync with MAX_IMAGE_SIZE in the backend.
const MAX_PHOTO_BYTES = 10 * 1024 * 1024;

interface UserDetails {
  gender: string;
  height: string;
  weight: string;
  age: string;
}

export const PhotoUploadForm = () => {
  const navigate = useNavigate();
  const { user, isAuthenticated, grantPhotoConsent } = useAuth();
  const [accepted, setAccepted] = useState(false);
  const [frontPhoto, setFrontPhoto] = useState<File | null>(null);
  const [sidePhoto, setSidePhoto] = useState<File | null>(null);
  const [userDetails, setUserDetails] = useState<UserDetails>({
    gender: "",
    height: "",
    weight: "",
    age: "",
  });
  const [isUploading, setIsUploading] = useState(false);
  const [errors, setErrors] = useState<Partial<UserDetails>>({});

  // Verificar se o usuário está autenticado
  if (!isAuthenticated) {
    navigate("/login");
    return null;
  }

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>, type: "front" | "side") => {
    const file = event.target.files?.[0];
    if (file) {
      if (file.size > MAX_PHOTO_BYTES) {
        toast.error("Each photo must be at most 10 MB");
      } else if (file.type.startsWith("image/")) {
        if (type === "front") {
          setFrontPhoto(file);
        } else {
          setSidePhoto(file);
        }
      } else {
        alert("Please upload a valid image file");
      }
    }
  };

  const handleInputChange = (field: keyof UserDetails, value: string) => {
    setUserDetails((prev) => ({ ...prev, [field]: value }));
    // Clear error when user starts typing
    if (errors[field]) {
      setErrors((prev) => ({ ...prev, [field]: "" }));
    }
  };

  const validateForm = (): boolean => {
    const newErrors: Partial<UserDetails> = {};

    if (!userDetails.gender) newErrors.gender = "Gender is required";
    if (!userDetails.height) newErrors.height = "Height is required";
    if (!userDetails.weight) newErrors.weight = "Weight is required";
    if (!userDetails.age) newErrors.age = "Age is required";

    // Validate numeric fields
    if (
      userDetails.height &&
      (isNaN(Number(userDetails.height)) ||
        Number(userDetails.height) < HEIGHT_RANGE_CM[0] ||
        Number(userDetails.height) > HEIGHT_RANGE_CM[1])
    ) {
      newErrors.height = `Height must be between ${HEIGHT_RANGE_CM[0]} and ${HEIGHT_RANGE_CM[1]} cm`;
    }
    if (
      userDetails.weight &&
      (isNaN(Number(userDetails.weight)) ||
        Number(userDetails.weight) < WEIGHT_RANGE_KG[0] ||
        Number(userDetails.weight) > WEIGHT_RANGE_KG[1])
    ) {
      newErrors.weight = `Weight must be between ${WEIGHT_RANGE_KG[0]} and ${WEIGHT_RANGE_KG[1]} kg`;
    }
    if (
      userDetails.age &&
      (isNaN(Number(userDetails.age)) ||
        Number(userDetails.age) < MIN_AGE ||
        Number(userDetails.age) > 120)
    ) {
      newErrors.age = `Age must be between ${MIN_AGE} and 120`;
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!frontPhoto || !sidePhoto) {
      toast.error("Please upload both front and side photos");
      return;
    }

    if (!validateForm()) {
      toast.error("Please fill in all required fields correctly");
      return;
    }

    setIsUploading(true);

    const formData = new FormData();
    formData.append("front_photo", frontPhoto);
    formData.append("side_photo", sidePhoto);
    formData.append("gender", userDetails.gender);
    formData.append("height", userDetails.height);
    formData.append("weight", userDetails.weight);
    formData.append("age", userDetails.age);

    try {
      if (!user?.has_photo_consent) await grantPhotoConsent();

      const data = await apiRequest<{ measurement: object }>("/measurements/upload-photos", {
        method: "POST",
        form: formData,
        fallback: "Upload failed",
      });

      toast.success("Photos uploaded and measurements calculated successfully!");
      navigate("/dashboard", { state: { measurements: data.measurement } });
    } catch (error) {
      console.error("Upload error:", error);
      toast.error(`Upload failed: ${getErrorMessage(error)}`);
    } finally {
      setIsUploading(false);
    }
  };

  const isFormValid =
    frontPhoto &&
    sidePhoto &&
    userDetails.gender &&
    userDetails.height &&
    userDetails.weight &&
    userDetails.age &&
    (user?.has_photo_consent || accepted);

  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-50 via-white to-purple-50 py-12 px-4">
      <div className="max-w-4xl mx-auto">
        <div className="text-center mb-12">
          <div className="inline-flex items-center justify-center w-16 h-16 bg-indigo-100 rounded-full mb-4">
            <User className="h-8 w-8 text-indigo-600" />
          </div>
          <h1 className="text-4xl font-bold text-gray-900 mb-4">Body Analysis</h1>
          <p className="text-xl text-gray-600 max-w-2xl mx-auto">
            Upload your photos and provide your details for accurate body measurements and analysis
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-8">
          {/* User Details Section */}
          <div className="bg-white rounded-2xl shadow-xl p-8 border border-gray-100">
            <div className="flex items-center mb-6">
              <Users className="h-6 w-6 text-indigo-600 mr-3" />
              <h2 className="text-2xl font-semibold text-gray-900">Personal Information</h2>
            </div>

            <div className="grid md:grid-cols-2 gap-6">
              {/* Gender */}
              <div className="space-y-2">
                <label htmlFor="gender" className="block text-sm font-medium text-gray-700">
                  Gender
                </label>
                <select
                  id="gender"
                  value={userDetails.gender}
                  onChange={(e) => handleInputChange("gender", e.target.value)}
                  className={`w-full px-4 py-3 border rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition-colors ${
                    errors.gender ? "border-red-300 bg-red-50" : "border-gray-300"
                  }`}
                >
                  <option value="">Select gender</option>
                  <option value="male">Male</option>
                  <option value="female">Female</option>
                  <option value="other">Other</option>
                </select>
                {errors.gender && <p className="text-sm text-red-600">{errors.gender}</p>}
                <p className="text-xs text-gray-500">
                  Male or female improves accuracy. With &quot;Other&quot;, only height, weight and
                  the photos are used.
                </p>
              </div>

              {/* Age */}
              <div className="space-y-2">
                <label htmlFor="age" className="block text-sm font-medium text-gray-700">
                  <Calendar className="inline h-4 w-4 mr-1" />
                  Age (years)
                </label>
                <input
                  type="number"
                  id="age"
                  value={userDetails.age}
                  onChange={(e) => handleInputChange("age", e.target.value)}
                  placeholder="25"
                  min={MIN_AGE}
                  max="120"
                  className={`w-full px-4 py-3 border rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition-colors ${
                    errors.age ? "border-red-300 bg-red-50" : "border-gray-300"
                  }`}
                />
                {errors.age && <p className="text-sm text-red-600">{errors.age}</p>}
              </div>

              {/* Height */}
              <div className="space-y-2">
                <label htmlFor="height" className="block text-sm font-medium text-gray-700">
                  <Ruler className="inline h-4 w-4 mr-1" />
                  Height (cm)
                </label>
                <input
                  type="number"
                  id="height"
                  value={userDetails.height}
                  onChange={(e) => handleInputChange("height", e.target.value)}
                  placeholder="170"
                  min={HEIGHT_RANGE_CM[0]}
                  max={HEIGHT_RANGE_CM[1]}
                  className={`w-full px-4 py-3 border rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition-colors ${
                    errors.height ? "border-red-300 bg-red-50" : "border-gray-300"
                  }`}
                />
                {errors.height && <p className="text-sm text-red-600">{errors.height}</p>}
              </div>

              {/* Weight */}
              <div className="space-y-2">
                <label htmlFor="weight" className="block text-sm font-medium text-gray-700">
                  <Scale className="inline h-4 w-4 mr-1" />
                  Weight (kg)
                </label>
                <input
                  type="number"
                  id="weight"
                  value={userDetails.weight}
                  onChange={(e) => handleInputChange("weight", e.target.value)}
                  placeholder="70"
                  min={WEIGHT_RANGE_KG[0]}
                  max={WEIGHT_RANGE_KG[1]}
                  step="0.1"
                  className={`w-full px-4 py-3 border rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition-colors ${
                    errors.weight ? "border-red-300 bg-red-50" : "border-gray-300"
                  }`}
                />
                {errors.weight && <p className="text-sm text-red-600">{errors.weight}</p>}
              </div>
            </div>
          </div>

          <PhotoGuide />

          {/* Photo Upload Section */}
          <div className="bg-white rounded-2xl shadow-xl p-8 border border-gray-100">
            <div className="flex items-center mb-6">
              <ImageIcon className="h-6 w-6 text-indigo-600 mr-3" />
              <h2 className="text-2xl font-semibold text-gray-900">Photo Upload</h2>
            </div>

            <div className="grid md:grid-cols-2 gap-8">
              {/* Front Photo Upload */}
              <div className="space-y-4">
                <h3 className="text-lg font-medium text-gray-900">Front Photo</h3>
                <p className="text-sm text-gray-600 mb-4">
                  Upload a front-facing photo of your full body
                </p>

                <div className="relative">
                  <input
                    id="front-photo"
                    type="file"
                    accept="image/*"
                    onChange={(e) => handleFileChange(e, "front")}
                    className="absolute inset-0 w-full h-full opacity-0 cursor-pointer z-10"
                  />
                  <div
                    className={`border-2 border-dashed rounded-xl p-8 text-center transition-all duration-200 ${
                      frontPhoto
                        ? "border-green-300 bg-green-50"
                        : "border-gray-300 hover:border-indigo-400 hover:bg-indigo-50"
                    }`}
                  >
                    {frontPhoto ? (
                      <div className="space-y-3">
                        <PhotoPreview file={frontPhoto} />
                        <div>
                          <p className="font-medium text-green-700">{frontPhoto.name}</p>
                          <p className="text-sm text-green-600">
                            {(frontPhoto.size / 1024 / 1024).toFixed(2)} MB
                          </p>
                        </div>
                        <p className="text-sm text-green-600">✓ Front photo uploaded</p>
                      </div>
                    ) : (
                      <div className="space-y-3">
                        <Upload className="h-12 w-12 text-gray-400 mx-auto" />
                        <div>
                          <p className="text-lg font-medium text-gray-700">
                            Click to upload front photo
                          </p>
                          <p className="text-sm text-gray-500">PNG, JPG up to 10MB</p>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              </div>

              {/* Side Photo Upload */}
              <div className="space-y-4">
                <h3 className="text-lg font-medium text-gray-900">Side Photo</h3>
                <p className="text-sm text-gray-600 mb-4">
                  Upload a side-facing photo of your full body
                </p>

                <div className="relative">
                  <input
                    id="side-photo"
                    type="file"
                    accept="image/*"
                    onChange={(e) => handleFileChange(e, "side")}
                    className="absolute inset-0 w-full h-full opacity-0 cursor-pointer z-10"
                  />
                  <div
                    className={`border-2 border-dashed rounded-xl p-8 text-center transition-all duration-200 ${
                      sidePhoto
                        ? "border-green-300 bg-green-50"
                        : "border-gray-300 hover:border-indigo-400 hover:bg-indigo-50"
                    }`}
                  >
                    {sidePhoto ? (
                      <div className="space-y-3">
                        <PhotoPreview file={sidePhoto} />
                        <div>
                          <p className="font-medium text-green-700">{sidePhoto.name}</p>
                          <p className="text-sm text-green-600">
                            {(sidePhoto.size / 1024 / 1024).toFixed(2)} MB
                          </p>
                        </div>
                        <p className="text-sm text-green-600">✓ Side photo uploaded</p>
                      </div>
                    ) : (
                      <div className="space-y-3">
                        <Upload className="h-12 w-12 text-gray-400 mx-auto" />
                        <div>
                          <p className="text-lg font-medium text-gray-700">
                            Click to upload side photo
                          </p>
                          <p className="text-sm text-gray-500">PNG, JPG up to 10MB</p>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            </div>
          </div>

          {!user?.has_photo_consent && (
            <div className="bg-white rounded-2xl shadow-xl p-8 border border-gray-100">
              <label className="flex items-start gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={accepted}
                  onChange={(e) => setAccepted(e.target.checked)}
                  className="mt-1 h-4 w-4"
                />
                <span className="font-medium text-gray-900">{CONSENT_STATEMENT}</span>
              </label>
              <ul className="list-disc ml-12 mt-3 space-y-1 text-sm text-gray-600">
                {CONSENT_DETAILS.map((detail) => (
                  <li key={detail}>{detail}</li>
                ))}
              </ul>
              <Link
                to="/privacy"
                className="ml-7 mt-3 inline-block text-sm underline text-indigo-600"
              >
                Read the privacy policy
              </Link>
            </div>
          )}

          {/* Submit Button */}
          <div className="text-center">
            <button
              type="submit"
              disabled={!isFormValid || isUploading}
              className={`inline-flex items-center px-8 py-4 text-lg font-semibold rounded-xl transition-all duration-200 ${
                isFormValid && !isUploading
                  ? "bg-indigo-600 hover:bg-indigo-700 text-white shadow-lg hover:shadow-xl transform hover:-translate-y-0.5"
                  : "bg-gray-300 text-gray-500 cursor-not-allowed"
              }`}
            >
              {isUploading ? (
                <>
                  <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white mr-3"></div>
                  Processing Your Analysis...
                </>
              ) : (
                <>
                  <User className="mr-3 h-5 w-5" />
                  Analyze My Body
                </>
              )}
            </button>

            {!isFormValid && (
              <p className="mt-3 text-sm text-gray-500">
                Fill in all the fields, choose both photos and accept the consent to continue
              </p>
            )}
          </div>
        </form>
      </div>
    </div>
  );
};
