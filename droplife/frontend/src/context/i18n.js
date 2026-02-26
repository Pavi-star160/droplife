import { create } from "zustand";

const translations = {
  en: {
    createAccount: "Create Account",
    fullName: "Full Name",
    email: "Email",
    phone: "Phone",
    password: "Password",
    user: "User",
    donor: "Donor",
    hospital: "Hospital",
    signUp: "Sign Up",
    signIn: "Sign In",
    welcomeBack: "Welcome Back",
    requestBlood: "Request Blood",
    rewards: "Rewards",
    profile: "Profile",
    emergencyRequest: "Emergency Request",
    disasterBanner: "Disaster Mode Active: Requests are prioritized",
    disasterMode: "Disaster Mode",
  },
  ta: {
    createAccount: "கணக்கு உருவாக்கவும்",
    fullName: "முழு பெயர்",
    email: "மின்னஞ்சல்",
    phone: "தொலைபேசி",
    password: "கடவுச்சொல்",
    user: "பயனர்",
    donor: "தானம் செய்பவர்",
    hospital: "மருத்துவமனை",
    signUp: "பதிவு செய்யவும்",
    signIn: "உள்நுழைக",
    welcomeBack: "மீண்டும் வரவேற்கிறோம்",
    requestBlood: "இரத்தத்தை கோரவும்",
    rewards: "வெகுமதிகள்",
    profile: "சுயவிவரம்",
    emergencyRequest: "அவசர கோரிக்கை",
    disasterBanner: "அபாய நிலை செயலில்: கோரிக்கைகள் முன்னுரிமை பெறும்",
    disasterMode: "அபாய நிலை",
  },
};

export const useI18n = create((set, get) => ({
  lang: "en",
  t: (key) => translations[get().lang][key] || key,
  setLang: (lang) => set({ lang }),
}));
