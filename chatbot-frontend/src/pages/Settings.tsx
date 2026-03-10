import Navigation from "@/shared/components/Navigation";
import SettingsForm from "@/features/settings/components/SettingsForm";
import PublicShell from "@/layouts/PublicShell";

const Settings = () => {
  return (
    <PublicShell nav={<Navigation />}>
      <SettingsForm />
    </PublicShell>
  );
};

export default Settings;
