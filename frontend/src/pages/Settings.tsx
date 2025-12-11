import Navigation from "@/shared/components/Navigation";
import SettingsForm from "@/features/settings/components/SettingsForm";

const Settings = () => {
  return (
    <div className="min-h-screen bg-background">
      <Navigation />
      <SettingsForm />
    </div>
  );
};

export default Settings;
