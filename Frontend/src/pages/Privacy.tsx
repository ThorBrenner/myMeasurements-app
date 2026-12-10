import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Link } from "react-router-dom";
import { User, Shield, Lock, Eye, Trash, Mail, type LucideIcon } from "lucide-react";

/** Contact for privacy requests. TODO: set a real address before publishing. */
const CONTACT_EMAIL: string | null = null;

const SECTIONS: { title: string; icon: LucideIcon; items: string[] }[] = [
  {
    title: "What we collect",
    icon: Eye,
    items: [
      "Account: your name, e-mail address and password. The password is stored only as a bcrypt hash.",
      "For each analysis: your height, weight, the estimated measurements and the date.",
      "Front and side photos of your body, used to estimate the measurements. They are analysed only after you consent, and the version and date of that consent are recorded.",
      "Gender is used in the calculation and is not saved. Age is sent with the form but is neither used nor saved.",
      "The server's technical logs may record your IP address, the pages requested and errors.",
    ],
  },
  {
    title: "What happens to your photos",
    icon: Shield,
    items: [
      "They are sent to the application server, which removes the background and keeps only your silhouette for the calculation.",
      "They are not saved. They are held only temporarily while the request is processed.",
      "They are not sent to other services and are not used to train models.",
    ],
  },
  {
    title: "Storage and protection",
    icon: Lock,
    items: [
      "Your account and results are kept in a database until you delete your account.",
      "Each account can read only its own measurements.",
      "Your browser keeps your session token and basic account data in local storage until you log out.",
      "The estimates can be wrong by several centimetres and are not medical advice.",
    ],
  },
  {
    title: "Deleting your data",
    icon: Trash,
    items: [
      "You can withdraw your consent to photo processing on your profile page.",
      "Use Delete account on your profile page. It permanently removes your account and all saved measurements.",
    ],
  },
];

const Privacy = () => {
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
              <Link to="/privacy" className="text-indigo-600 font-medium">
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

      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <div className="text-center mb-12">
          <Shield className="h-16 w-16 text-indigo-600 mx-auto mb-4" />
          <h2 className="text-3xl font-bold text-gray-900 mb-4">Privacy & Data Protection</h2>
          <p className="text-lg text-gray-600 max-w-2xl mx-auto">
            What this application collects, what it does with it and how to delete it. It is still
            in development.
          </p>
        </div>

        <div className="space-y-8">
          {SECTIONS.map(({ title, icon: Icon, items }) => (
            <Card key={title}>
              <CardHeader>
                <CardTitle className="flex items-center">
                  <Icon className="mr-2 h-5 w-5" />
                  {title}
                </CardTitle>
              </CardHeader>
              <CardContent>
                <ul className="list-disc text-gray-600 space-y-2 ml-5">
                  {items.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          ))}

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center">
                <Mail className="mr-2 h-5 w-5" />
                Contact
              </CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-gray-600">
                {CONTACT_EMAIL ?? "A contact address for privacy requests has not been set yet."}
              </p>
            </CardContent>
          </Card>
        </div>

        <div className="text-center mt-12">
          <p className="text-gray-500 text-sm">Last updated: December 10, 2026</p>
        </div>
      </main>
    </div>
  );
};

export default Privacy;
