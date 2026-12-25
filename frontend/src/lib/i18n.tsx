"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useSyncExternalStore,
} from "react";

export type Lang = "en" | "hi" | "ml";

export const LANGS: { code: Lang; label: string; name: string }[] = [
  { code: "en", label: "EN", name: "English" },
  { code: "hi", label: "हिं", name: "हिन्दी" },
  { code: "ml", label: "മല", name: "മലയാളം" },
];

/**
 * English text is the key. A missing translation falls back to English, so a
 * screen never shows a blank or a raw key.
 */
const DICT: Record<string, { hi: string; ml: string }> = {
  // Landing
  "Learn to drive in Pune, stress free.": {
    hi: "पुणे में बिना तनाव के गाड़ी चलाना सीखें।",
    ml: "പൂനെയിൽ ടെൻഷനില്ലാതെ ഡ്രൈവിംഗ് പഠിക്കൂ.",
  },
  "Cars with a second brake for the instructor, scooters, checked instructors, and pickup from home.":
    {
      hi: "इंस्ट्रक्टर के लिए दूसरे ब्रेक वाली कारें, स्कूटर, जाँचे हुए इंस्ट्रक्टर और घर से पिकअप।",
      ml: "ഇൻസ്ട്രക്ടർക്ക് രണ്ടാം ബ്രേക്കുള്ള കാറുകൾ, സ്കൂട്ടറുകൾ, പരിശോധിച്ച ഇൻസ്ട്രക്ടർമാർ, വീട്ടിൽ നിന്ന് പിക്കപ്പ്.",
    },
  "Start with one free trial lesson, no payment required.": {
    hi: "एक मुफ़्त ट्रायल क्लास से शुरू करें, कोई पैसा नहीं।",
    ml: "ഒരു സൗജന്യ ട്രയൽ ക്ലാസിൽ തുടങ്ങൂ, പണം വേണ്ട.",
  },
  "Book a free trial": { hi: "मुफ़्त ट्रायल बुक करें", ml: "സൗജന്യ ട്രയൽ ബുക്ക് ചെയ്യൂ" },
  "Already decided? Create account": {
    hi: "तय कर लिया? खाता बनाएँ",
    ml: "തീരുമാനിച്ചോ? അക്കൗണ്ട് ഉണ്ടാക്കൂ",
  },
  Courses: { hi: "कोर्स", ml: "കോഴ്സുകൾ" },
  "Open daily, 6 AM to 8 PM. Women instructors available on request.": {
    hi: "रोज़ खुला, सुबह 6 से रात 8 बजे तक। माँगने पर महिला इंस्ट्रक्टर उपलब्ध।",
    ml: "എല്ലാ ദിവസവും രാവിലെ 6 മുതൽ രാത്രി 8 വരെ. ആവശ്യപ്പെട്ടാൽ വനിതാ ഇൻസ്ട്രക്ടർ ലഭ്യം.",
  },
  "10 hours of riding, book 1 to 4 hours at a time": {
    hi: "10 घंटे की राइडिंग, एक बार में 1 से 4 घंटे बुक करें",
    ml: "10 മണിക്കൂർ റൈഡിംഗ്, ഒരു തവണ 1 മുതൽ 4 മണിക്കൂർ വരെ ബുക്ക് ചെയ്യാം",
  },
  "20 hours of driving, home pickup, 4 simulator runs": {
    hi: "20 घंटे की ड्राइविंग, घर से पिकअप, 4 सिम्युलेटर अभ्यास",
    ml: "20 മണിക്കൂർ ഡ്രൈവിംഗ്, വീട്ടിൽ നിന്ന് പിക്കപ്പ്, 4 സിമുലേറ്റർ പരിശീലനം",
  },
  "Car Learner (20 hours), plus help with licence office paperwork": {
    hi: "कार लर्नर (20 घंटे), साथ में लाइसेंस ऑफ़िस के कागज़ों में मदद",
    ml: "കാർ ലേണർ (20 മണിക്കൂർ), ഒപ്പം ലൈസൻസ് ഓഫീസ് പേപ്പർ ജോലികളിൽ സഹായം",
  },
  "Traffic and parking practice, by the hour": {
    hi: "ट्रैफ़िक और पार्किंग अभ्यास, घंटे के हिसाब से",
    ml: "ട്രാഫിക്, പാർക്കിംഗ് പരിശീലനം, മണിക്കൂർ അടിസ്ഥാനത്തിൽ",
  },
  "/ lesson": { hi: "/ क्लास", ml: "/ ക്ലാസ്" },

  // Login and sign up
  "Log in": { hi: "लॉग इन", ml: "ലോഗിൻ" },
  "Logging in...": { hi: "लॉग इन हो रहा है...", ml: "ലോഗിൻ ചെയ്യുന്നു..." },
  "Log in with your username and password, or continue with Google.": {
    hi: "अपने यूज़रनेम और पासवर्ड से लॉग इन करें, या Google से जारी रखें।",
    ml: "നിങ്ങളുടെ യൂസർനെയിമും പാസ്‌വേഡും ഉപയോഗിച്ച് ലോഗിൻ ചെയ്യൂ, അല്ലെങ്കിൽ Google വഴി തുടരൂ.",
  },
  "New to FirstGear?": { hi: "FirstGear पर नए हैं?", ml: "FirstGear-ൽ പുതിയതാണോ?" },
  "Pick a username and password to start learning.": {
    hi: "सीखना शुरू करने के लिए यूज़रनेम और पासवर्ड चुनें।",
    ml: "പഠനം തുടങ്ങാൻ ഒരു യൂസർനെയിമും പാസ്‌വേഡും തിരഞ്ഞെടുക്കൂ.",
  },
  "Password (8+ characters)": { hi: "पासवर्ड (8+ अक्षर)", ml: "പാസ്‌വേഡ് (8+ അക്ഷരങ്ങൾ)" },
  "Creating...": { hi: "बन रहा है...", ml: "തയ്യാറാക്കുന്നു..." },
  Username: { hi: "यूज़रनेम", ml: "യൂസർനെയിം" },
  Password: { hi: "पासवर्ड", ml: "പാസ്‌വേഡ്" },
  "Forgot password?": { hi: "पासवर्ड भूल गए?", ml: "പാസ്‌വേഡ് മറന്നോ?" },
  or: { hi: "या", ml: "അല്ലെങ്കിൽ" },
  "Continue with Google": { hi: "Google से जारी रखें", ml: "Google ഉപയോഗിച്ച് തുടരൂ" },
  "Book a trial / Ask a question": { hi: "ट्रायल बुक करें / सवाल पूछें", ml: "ട്രയൽ ബുക്ക് ചെയ്യൂ / ചോദ്യം ചോദിക്കൂ" },
  "Book a trial or enquire": { hi: "ट्रायल बुक करें या पूछताछ करें", ml: "ട്രയൽ ബുക്ക് ചെയ്യൂ അല്ലെങ്കിൽ അന്വേഷിക്കൂ" },
  "Start with one free trial lesson or send us a question, no payment required.": {
    hi: "एक मुफ़्त ट्रायल क्लास से शुरू करें या सवाल पूछें — कोई भुगतान नहीं।",
    ml: "സൗജന്യ ട്രയൽ ക്ലാസിൽ തുടങ്ങൂ അല്ലെങ്കിൽ ചോദ്യം ചോദിക്കൂ — പണം നൽകേണ്ടതില്ല.",
  },
  "Create account": { hi: "खाता बनाएँ", ml: "അക്കൗണ്ട് ഉണ്ടാക്കൂ" },
  "Try it as…": { hi: "इस रूप में आज़माएँ…", ml: "ഇങ്ങനെ പരീക്ഷിക്കൂ…" },
  "One click logs you in as a sample person. No password needed.": {
    hi: "एक क्लिक में सैंपल व्यक्ति के रूप में लॉग इन। पासवर्ड नहीं चाहिए।",
    ml: "ഒരു ക്ലിക്കിൽ സാമ്പിൾ ആളായി ലോഗിൻ. പാസ്‌വേഡ് വേണ്ട.",
  },
  "Book a free trial ": { hi: "मुफ़्त ट्रायल बुक करें", ml: "സൗജന്യ ട്രയൽ ബുക്ക് ചെയ്യൂ" },
  "Full name": { hi: "पूरा नाम", ml: "മുഴുവൻ പേര്" },
  "Mobile number": { hi: "मोबाइल नंबर", ml: "മൊബൈൽ നമ്പർ" },
  "Email (optional)": { hi: "ईमेल (ज़रूरी नहीं)", ml: "ഇമെയിൽ (നിർബന്ധമില്ല)" },
  "Already have an account?": {
    hi: "पहले से खाता है?",
    ml: "ഇതിനകം അക്കൗണ്ട് ഉണ്ടോ?",
  },

  // Roles
  Owner: { hi: "मालिक", ml: "ഉടമ" },
  Staff: { hi: "स्टाफ़", ml: "സ്റ്റാഫ്" },
  Instructor: { hi: "इंस्ट्रक्टर", ml: "ഇൻസ്ട്രക്ടർ" },
  Learner: { hi: "लर्नर", ml: "പഠിതാവ്" },
  Parent: { hi: "माता-पिता", ml: "രക്ഷിതാവ്" },
  Mechanic: { hi: "मैकेनिक", ml: "മെക്കാനിക്" },

  // App menu (learner and parent first)
  Dashboard: { hi: "होम", ml: "ഹോം" },
  Home: { hi: "होम", ml: "ഹോം" },
  Licence: { hi: "लाइसेंस", ml: "ലൈസൻസ്" },
  Parents: { hi: "माता-पिता", ml: "രക്ഷിതാക്കൾ" },
  Steps: { hi: "चरण", ml: "ഘട്ടങ്ങൾ" },
  Schedule: { hi: "मेरी क्लास", ml: "എന്റെ ക്ലാസുകൾ" },
  Practice: { hi: "टेस्ट अभ्यास", ml: "ടെസ്റ്റ് പരിശീലനം" },
  Tracking: { hi: "कार कहाँ है", ml: "കാർ എവിടെ" },
  Billing: { hi: "फ़ीस", ml: "ഫീസ്" },
  Licences: { hi: "लाइसेंस", ml: "ലൈസൻസ്" },
  Documents: { hi: "मेरे कागज़", ml: "എന്റെ രേഖകൾ" },
  Guardians: { hi: "अभिभावक", ml: "രക്ഷിതാക്കൾ" },
  "Show me around": { hi: "मुझे घुमाकर दिखाएँ", ml: "എനിക്ക് ചുറ്റും കാണിക്കൂ" },
  Logout: { hi: "लॉग आउट", ml: "ലോഗൗട്ട്" },
  "Logging out...": { hi: "लॉग आउट हो रहा है...", ml: "ലോഗൗട്ട് ചെയ്യുന്നു..." },
  Welcome: { hi: "नमस्ते", ml: "സ്വാഗതം" },

  // Guide
  Skip: { hi: "छोड़ें", ml: "ഒഴിവാക്കൂ" },
  Next: { hi: "आगे", ml: "അടുത്തത്" },
  "Got it": { hi: "समझ गया", ml: "മനസ്സിലായി" },
  of: { hi: "में से", ml: "/" },
  "Start here": { hi: "यहाँ से शुरू करें", ml: "ഇവിടെ തുടങ്ങൂ" },
  "Book one free lesson. No payment. We call you to fix the time.": {
    hi: "एक मुफ़्त क्लास बुक करें। कोई पैसा नहीं। समय तय करने के लिए हम आपको फ़ोन करेंगे।",
    ml: "ഒരു സൗജന്യ ക്ലാസ് ബുക്ക് ചെയ്യൂ. പണം വേണ്ട. സമയം ഉറപ്പിക്കാൻ ഞങ്ങൾ വിളിക്കും.",
  },
  "Courses and prices": { hi: "कोर्स और दाम", ml: "കോഴ്സുകളും നിരക്കും" },
  "Every course and what it costs, all in one list.": {
    hi: "हर कोर्स और उसका दाम, एक ही सूची में।",
    ml: "എല്ലാ കോഴ്സുകളും അവയുടെ നിരക്കും ഒരു ലിസ്റ്റിൽ.",
  },
  "Already learning with us?": {
    hi: "पहले से हमारे साथ सीख रहे हैं?",
    ml: "ഇതിനകം ഞങ്ങളോടൊപ്പം പഠിക്കുന്നുണ്ടോ?",
  },
  "Log in here to see your lessons, fees and test dates.": {
    hi: "अपनी क्लास, फ़ीस और टेस्ट की तारीख़ देखने के लिए यहाँ लॉग इन करें।",
    ml: "ക്ലാസുകൾ, ഫീസ്, ടെസ്റ്റ് തീയതികൾ കാണാൻ ഇവിടെ ലോഗിൻ ചെയ്യൂ.",
  },
  "Your lessons": { hi: "आपकी क्लास", ml: "നിങ്ങളുടെ ക്ലാസുകൾ" },
  "Book a lesson or cancel one you cannot make.": {
    hi: "क्लास बुक करें, या जिसमें नहीं आ सकते उसे रद्द करें।",
    ml: "ക്ലാസ് ബുക്ക് ചെയ്യൂ, വരാൻ കഴിയാത്തത് റദ്ദാക്കൂ.",
  },
  Fees: { hi: "फ़ीस", ml: "ഫീസ്" },
  "See what you owe and pay online.": {
    hi: "देखें कितना बाकी है और ऑनलाइन भुगतान करें।",
    ml: "എത്ര ബാക്കിയുണ്ടെന്ന് കണ്ട് ഓൺലൈനായി അടയ്ക്കൂ.",
  },
  "Test practice": { hi: "टेस्ट अभ्यास", ml: "ടെസ്റ്റ് പരിശീലനം" },
  "Practice questions for the licence test.": {
    hi: "लाइसेंस टेस्ट के अभ्यास प्रश्न।",
    ml: "ലൈസൻസ് ടെസ്റ്റിനുള്ള പരിശീലന ചോദ്യങ്ങൾ.",
  },
  "Where is my car?": { hi: "मेरी कार कहाँ है?", ml: "എന്റെ കാർ എവിടെ?" },
  "See the pickup car on a map before your lesson.": {
    hi: "क्लास से पहले पिकअप कार नक्शे पर देखें।",
    ml: "ക്ലാസിന് മുമ്പ് പിക്കപ്പ് കാർ മാപ്പിൽ കാണൂ.",
  },
  "Your papers": { hi: "आपके कागज़", ml: "നിങ്ങളുടെ രേഖകൾ" },
  "Upload your ID and photos safely. Only the school can see them.": {
    hi: "अपना पहचान पत्र और फ़ोटो सुरक्षित अपलोड करें। सिर्फ़ स्कूल इन्हें देख सकता है।",
    ml: "തിരിച്ചറിയൽ രേഖയും ഫോട്ടോയും സുരക്ഷിതമായി അപ്‌ലോഡ് ചെയ്യൂ. സ്കൂളിന് മാത്രമേ കാണാൻ കഴിയൂ.",
  },
  Lessons: { hi: "क्लास", ml: "ക്ലാസുകൾ" },
  "Your child's lessons, past and coming up.": {
    hi: "आपके बच्चे की पिछली और आने वाली क्लास।",
    ml: "നിങ്ങളുടെ കുട്ടിയുടെ കഴിഞ്ഞതും വരാനിരിക്കുന്നതുമായ ക്ലാസുകൾ.",
  },
  "See what is owed and pay online.": {
    hi: "देखें कितना बाकी है और ऑनलाइन भुगतान करें।",
    ml: "എത്ര ബാക്കിയുണ്ടെന്ന് കണ്ട് ഓൺലൈനായി അടയ്ക്കൂ.",
  },
  "Where is the car?": { hi: "कार कहाँ है?", ml: "കാർ എവിടെ?" },
  "See the car on a map during a lesson.": {
    hi: "क्लास के दौरान कार नक्शे पर देखें।",
    ml: "ക്ലാസ് നടക്കുമ്പോൾ കാർ മാപ്പിൽ കാണൂ.",
  },

  // Learner home
  "What would you like to do?": {
    hi: "आप क्या करना चाहेंगे?",
    ml: "നിങ്ങൾക്ക് എന്താണ് ചെയ്യേണ്ടത്?",
  },
  "Book or cancel a lesson": {
    hi: "क्लास बुक या रद्द करें",
    ml: "ക്ലാസ് ബുക്ക് ചെയ്യൂ അല്ലെങ്കിൽ റദ്ദാക്കൂ",
  },
  "Pay your fees": { hi: "फ़ीस भरें", ml: "ഫീസ് അടയ്ക്കൂ" },
  "Practise for the licence test": {
    hi: "लाइसेंस टेस्ट का अभ्यास करें",
    ml: "ലൈസൻസ് ടെസ്റ്റിന് പരിശീലിക്കൂ",
  },
  "See where the pickup car is": {
    hi: "देखें पिकअप कार कहाँ है",
    ml: "പിക്കപ്പ് കാർ എവിടെയെന്ന് കാണൂ",
  },
  "Your licence steps and test dates": {
    hi: "आपके लाइसेंस के कदम और टेस्ट की तारीख़",
    ml: "ലൈസൻസ് ഘട്ടങ്ങളും ടെസ്റ്റ് തീയതികളും",
  },
  "Upload your ID and photos": {
    hi: "पहचान पत्र और फ़ोटो अपलोड करें",
    ml: "തിരിച്ചറിയൽ രേഖയും ഫോട്ടോയും അപ്‌ലോഡ് ചെയ്യൂ",
  },
  "Choose what a parent can see": {
    hi: "चुनें कि माता-पिता क्या देख सकते हैं",
    ml: "രക്ഷിതാവിന് എന്ത് കാണാമെന്ന് തിരഞ്ഞെടുക്കൂ",
  },
  "Your next lesson": { hi: "आपकी अगली क्लास", ml: "നിങ്ങളുടെ അടുത്ത ക്ലാസ്" },
  "No lesson booked yet": {
    hi: "अभी कोई क्लास बुक नहीं",
    ml: "ഇതുവരെ ക്ലാസ് ബുക്ക് ചെയ്തിട്ടില്ല",
  },
  "Book one now": { hi: "अभी बुक करें", ml: "ഇപ്പോൾ ബുക്ക് ചെയ്യൂ" },
  "Fees to pay": { hi: "भरने वाली फ़ीस", ml: "അടയ്ക്കാനുള്ള ഫീസ്" },
  "Pay now": { hi: "अभी भुगतान करें", ml: "ഇപ്പോൾ അടയ്ക്കൂ" },
  "Nothing to pay": { hi: "कुछ भी बाकी नहीं", ml: "ഒന്നും അടയ്ക്കാനില്ല" },
  "Lesson booked. You can see it in the list.": {
    hi: "क्लास बुक हो गई। आप इसे सूची में देख सकते हैं।",
    ml: "ക്ലാസ് ബുക്ക് ചെയ്തു. ലിസ്റ്റിൽ കാണാം.",
  },
  Skills: { hi: "कौशल", ml: "കഴിവുകൾ" },
  "lessons done": { hi: "क्लास पूरी", ml: "ക്ലാസുകൾ കഴിഞ്ഞു" },
  "Pick a time": { hi: "समय चुनें", ml: "സമയം തിരഞ്ഞെടുക്കൂ" },
  "Choose a learner first.": {
    hi: "पहले लर्नर चुनें।",
    ml: "ആദ്യം പഠിതാവിനെ തിരഞ്ഞെടുക്കൂ.",
  },
  "No free times on this day. Try another date.": {
    hi: "इस दिन कोई समय खाली नहीं। दूसरी तारीख़ आज़माएँ।",
    ml: "ഈ ദിവസം ഒഴിവുള്ള സമയമില്ല. മറ്റൊരു തീയതി നോക്കൂ.",
  },
  "Booking...": { hi: "बुक हो रहा है...", ml: "ബുക്ക് ചെയ്യുന്നു..." },
  "Book this lesson": { hi: "यह क्लास बुक करें", ml: "ഈ ക്ലാസ് ബുക്ക് ചെയ്യൂ" },
  Cancel: { hi: "रद्द करें", ml: "റദ്ദാക്കൂ" },
  "Book a lesson": { hi: "क्लास बुक करें", ml: "ക്ലാസ് ബുക്ക് ചെയ്യൂ" },
  "Tap a bill to see details or pay.": {
    hi: "विवरण देखने या भुगतान करने के लिए बिल पर टैप करें।",
    ml: "വിവരങ്ങൾ കാണാനോ അടയ്ക്കാനോ ബില്ലിൽ ടാപ്പ് ചെയ്യൂ.",
  },
  "No bills yet.": { hi: "अभी कोई बिल नहीं।", ml: "ഇതുവരെ ബില്ലുകളില്ല." },
  "Draft bill": { hi: "ड्राफ़्ट बिल", ml: "ഡ്രാഫ്റ്റ് ബിൽ" },
  Paid: { hi: "भुगतान हुआ", ml: "അടച്ചു" },
  "Still to pay": { hi: "बाकी", ml: "ബാക്കി" },
  Pay: { hi: "भुगतान करें", ml: "അടയ്ക്കൂ" },
  Open: { hi: "खोलें", ml: "തുറക്കൂ" },
  "Not paid": { hi: "भुगतान नहीं हुआ", ml: "അടച്ചിട്ടില്ല" },
  "Part paid": { hi: "कुछ भुगतान हुआ", ml: "ഭാഗികമായി അടച്ചു" },
  Booked: { hi: "बुक है", ml: "ബുക്ക് ചെയ്തു" },
  "Cancelled late": { hi: "देर से रद्द", ml: "വൈകി റദ്ദാക്കി" },
  Cancelled: { hi: "रद्द", ml: "റദ്ദാക്കി" },
  Done: { hi: "पूरा", ml: "കഴിഞ്ഞു" },
  Missed: { hi: "छूट गई", ml: "നഷ്ടമായി" },
  "Bill details": { hi: "बिल का विवरण", ml: "ബിൽ വിവരങ്ങൾ" },
  "School fee": { hi: "स्कूल फ़ीस", ml: "സ്കൂൾ ഫീസ്" },
  "GST (tax)": { hi: "GST (टैक्स)", ml: "GST (നികുതി)" },
  "Government licence fee": { hi: "सरकारी लाइसेंस फ़ीस", ml: "സർക്കാർ ലൈസൻസ് ഫീസ്" },
  Total: { hi: "कुल", ml: "ആകെ" },
  "Download receipt": { hi: "रसीद डाउनलोड करें", ml: "രസീത് ഡൗൺലോഡ് ചെയ്യൂ" },
  "Pay by UPI QR": { hi: "UPI QR से भुगतान", ml: "UPI QR വഴി അടയ്ക്കൂ" },
  "Send pay link": { hi: "भुगतान लिंक भेजें", ml: "പേയ്‌മെന്റ് ലിങ്ക് അയയ്ക്കൂ" },
  "Payments made": { hi: "किए गए भुगतान", ml: "അടച്ച തുകകൾ" },
  "No payments yet.": { hi: "अभी कोई भुगतान नहीं।", ml: "ഇതുവരെ പണമടച്ചിട്ടില്ല." },
  Language: { hi: "भाषा", ml: "ഭാഷ" },
  "Your documents": { hi: "आपके दस्तावेज़", ml: "നിങ്ങളുടെ രേഖകൾ" },
  "Send your ID and licence here. The school checks them and you'll see the result below.":
    {
      hi: "अपना ID और लाइसेंस यहाँ भेजें। स्कूल उन्हें जाँचेगा और नतीजा नीचे दिखेगा।",
      ml: "നിങ്ങളുടെ ID-യും ലൈസൻസും ഇവിടെ അയയ്ക്കൂ. സ്കൂൾ അവ പരിശോധിക്കും, ഫലം താഴെ കാണാം.",
    },
  "Files are stored locked (encrypted). Only you and the school office can open them.":
    {
      hi: "फ़ाइलें लॉक (एन्क्रिप्ट) करके रखी जाती हैं। सिर्फ़ आप और स्कूल ऑफ़िस उन्हें खोल सकते हैं।",
      ml: "ഫയലുകൾ ലോക്ക് (എൻക്രിപ്റ്റ്) ചെയ്താണ് സൂക്ഷിക്കുന്നത്. നിങ്ങൾക്കും സ്കൂൾ ഓഫീസിനും മാത്രമേ തുറക്കാനാകൂ.",
    },
  Checked: { hi: "जाँचा गया", ml: "പരിശോധിച്ചു" },
  "Waiting to be checked": { hi: "जाँच बाकी", ml: "പരിശോധന കാത്തിരിക്കുന്നു" },
  "New copy needed": { hi: "नई कॉपी चाहिए", ml: "പുതിയ കോപ്പി വേണം" },
  Erased: { hi: "मिटा दिया गया", ml: "മായ്ച്ചു" },
  "You haven't sent any documents yet.": {
    hi: "आपने अभी कोई दस्तावेज़ नहीं भेजा है।",
    ml: "നിങ്ങൾ ഇതുവരെ രേഖകളൊന്നും അയച്ചിട്ടില്ല.",
  },
  sent: { hi: "भेजा", ml: "അയച്ചത്" },
  Reason: { hi: "कारण", ml: "കാരണം" },
  "Aadhaar card": { hi: "आधार कार्ड", ml: "ആധാർ കാർഡ്" },
  "Address proof": { hi: "पते का प्रमाण", ml: "വിലാസ രേഖ" },
  Photo: { hi: "फ़ोटो", ml: "ഫോട്ടോ" },
  "Learner's licence": { hi: "लर्नर लाइसेंस", ml: "ലേണേഴ്സ് ലൈസൻസ്" },
  "Other document": { hi: "अन्य दस्तावेज़", ml: "മറ്റ് രേഖ" },
  "Send a document": { hi: "दस्तावेज़ भेजें", ml: "രേഖ അയയ്ക്കുക" },
  "Stored locked": { hi: "लॉक करके रखा जाता है", ml: "ലോക്ക് ചെയ്ത് സൂക്ഷിക്കുന്നു" },
  "Drop a photo or PDF here (up to 5 MB)": {
    hi: "फ़ोटो या PDF यहाँ डालें (5 MB तक)",
    ml: "ഫോട്ടോ അല്ലെങ്കിൽ PDF ഇവിടെ ഇടുക (5 MB വരെ)",
  },
  "Which document is it?": { hi: "यह कौन सा दस्तावेज़ है?", ml: "ഇത് ഏത് രേഖയാണ്?" },
  "Aadhaar number (we only keep the last 4 digits)": {
    hi: "आधार नंबर (हम सिर्फ़ आख़िरी 4 अंक रखते हैं)",
    ml: "ആധാർ നമ്പർ (അവസാന 4 അക്കങ്ങൾ മാത്രം സൂക്ഷിക്കും)",
  },
  "Sending...": { hi: "भेज रहे हैं...", ml: "അയയ്ക്കുന്നു..." },
  "Send to the school": { hi: "स्कूल को भेजें", ml: "സ്കൂളിലേക്ക് അയയ്ക്കുക" },
  "Sent. The school will check it.": {
    hi: "भेज दिया। स्कूल इसे जाँचेगा।",
    ml: "അയച്ചു. സ്കൂൾ ഇത് പരിശോധിക്കും.",
  },
  "Book a session": { hi: "सेशन बुक करें", ml: "സെഷൻ ബുക്ക് ചെയ്യുക" },
  "Book a session from one hour to another. Each hour uses one of your course hours.":
    {
      hi: "एक घंटे से दूसरे घंटे तक सेशन बुक करें। हर घंटा आपके कोर्स का एक घंटा लेता है।",
      ml: "ഒരു മണിക്കൂർ മുതൽ മറ്റൊന്ന് വരെ സെഷൻ ബുക്ക് ചെയ്യുക. ഓരോ മണിക്കൂറും നിങ്ങളുടെ കോഴ്‌സിലെ ഒരു മണിക്കൂർ എടുക്കും.",
    },
  "Which day?": { hi: "कौन सा दिन?", ml: "ഏത് ദിവസം?" },
  "How long?": { hi: "कितनी देर?", ml: "എത്ര നേരം?" },
  "Pick a free time": { hi: "खाली समय चुनें", ml: "ഒഴിവുള്ള സമയം തിരഞ്ഞെടുക്കുക" },
  "Book this session": { hi: "यह सेशन बुक करें", ml: "ഈ സെഷൻ ബുക്ക് ചെയ്യുക" },
  "No free time that day for this length. Try another day or a shorter session.":
    {
      hi: "उस दिन इतनी देर का खाली समय नहीं है। दूसरा दिन या छोटा सेशन चुनें।",
      ml: "ആ ദിവസം ഇത്ര നേരത്തേക്ക് ഒഴിവില്ല. മറ്റൊരു ദിവസമോ ചെറിയ സെഷനോ നോക്കൂ.",
    },
  "Cancelled. Less than 3 hours' notice, so the hours still count.": {
    hi: "रद्द हुआ। 3 घंटे से कम पहले बताया, इसलिए घंटे गिने जाएंगे।",
    ml: "റദ്ദാക്കി. 3 മണിക്കൂറിൽ താഴെ മുൻപ് അറിയിച്ചതിനാൽ മണിക്കൂറുകൾ കണക്കാക്കും.",
  },
  "Cancelled. The hours are back.": {
    hi: "रद्द हुआ। घंटे वापस मिल गए।",
    ml: "റദ്ദാക്കി. മണിക്കൂറുകൾ തിരികെ കിട്ടി.",
  },
  "Coming up": { hi: "आने वाले", ml: "വരാനിരിക്കുന്നത്" },
  "Nothing booked yet. Pick a day and time above.": {
    hi: "अभी कुछ बुक नहीं है। ऊपर दिन और समय चुनें।",
    ml: "ഇതുവരെ ഒന്നും ബുക്ക് ചെയ്തിട്ടില്ല. മുകളിൽ ദിവസവും സമയവും തിരഞ്ഞെടുക്കൂ.",
  },
  Today: { hi: "आज", ml: "ഇന്ന്" },
  Tomorrow: { hi: "कल", ml: "നാളെ" },
  hour: { hi: "घंटा", ml: "മണിക്കൂർ" },
  hours: { hi: "घंटे", ml: "മണിക്കൂർ" },
  "hours done": { hi: "घंटे पूरे", ml: "മണിക്കൂർ കഴിഞ്ഞു" },
  "hours booked": { hi: "घंटे बुक", ml: "മണിക്കൂർ ബുക്ക് ചെയ്തു" },
  "hours left": { hi: "घंटे बाकी", ml: "മണിക്കൂർ ബാക്കി" },
  "No course hours left · extra hours ₹450 each": {
    hi: "कोर्स के घंटे खत्म · अतिरिक्त घंटा ₹450",
    ml: "കോഴ്‌സ് മണിക്കൂറുകൾ തീർന്നു · അധിക മണിക്കൂർ ₹450",
  },
  extra: { hi: "अतिरिक्त", ml: "അധികം" },
  Receipt: { hi: "रसीद", ml: "രസീത്" },
  "Cancel session": { hi: "सेशन रद्द करें", ml: "സെഷൻ റദ്ദാക്കുക" },
  Close: { hi: "बंद करें", ml: "അടയ്ക്കുക" },
  "Your FirstGear ID": { hi: "आपकी FirstGear ID", ml: "നിങ്ങളുടെ FirstGear ID" },
  "FirstGear ID": { hi: "FirstGear ID", ml: "FirstGear ID" },
  "View my ID": { hi: "मेरी ID देखें", ml: "എന്റെ ID കാണുക" },
  "Show this at the school office or to your instructor.": {
    hi: "इसे स्कूल ऑफ़िस या अपने इंस्ट्रक्टर को दिखाएँ।",
    ml: "ഇത് സ്കൂൾ ഓഫീസിലോ ഇൻസ്ട്രക്ടറെയോ കാണിക്കൂ.",
  },
  "Member since": { hi: "कब से सदस्य", ml: "അംഗമായത്" },
  "Copy ID": { hi: "ID कॉपी करें", ml: "ID കോപ്പി ചെയ്യൂ" },
  "ID copied": { hi: "ID कॉपी हो गई", ml: "ID കോപ്പി ആയി" },
  Role: { hi: "भूमिका", ml: "റോൾ" },
  Phone: { hi: "फ़ोन", ml: "ഫോൺ" },
  Email: { hi: "ईमेल", ml: "ഇമെയിൽ" },
  "See all bills": { hi: "सारे बिल देखें", ml: "എല്ലാ ബില്ലുകളും" },
  "All paid. Nothing to pay right now.": {
    hi: "सब भर दिया। अभी कुछ नहीं देना है।",
    ml: "എല്ലാം അടച്ചു. ഇപ്പോൾ ഒന്നും അടയ്ക്കാനില്ല.",
  },
  "paid bills": { hi: "भरे हुए बिल", ml: "അടച്ച ബില്ലുകൾ" },
  "Payment page opened in a new tab.": {
    hi: "पेमेंट पेज नए टैब में खुला।",
    ml: "പേയ്മെന്റ് പേജ് പുതിയ ടാബിൽ തുറന്നു.",
  },
  Bill: { hi: "बिल", ml: "ബിൽ" },
  "Learn to drive in Pune,": {
    hi: "पुणे में गाड़ी चलाना सीखें,",
    ml: "പുണെയിൽ ഡ്രൈവിംഗ് പഠിക്കൂ,",
  },
  "and stress free.": { hi: "और बिना तनाव के।", ml: "ടെൻഷനില്ലാതെ." },
  "Driving school · Pune": { hi: "ड्राइविंग स्कूल · पुणे", ml: "ഡ്രൈവിംഗ് സ്കൂൾ · പുണെ" },
  "Free trial lesson · no payment": {
    hi: "मुफ़्त ट्रायल क्लास · कोई पैसा नहीं",
    ml: "സൗജന്യ ട്രയൽ ക്ലാസ് · പണം വേണ്ട",
  },
  "Pick the one that fits you.": {
    hi: "जो आपके लिए सही हो, चुनें।",
    ml: "നിങ്ങൾക്ക് പറ്റിയത് തിരഞ്ഞെടുക്കൂ.",
  },
  "Live map": { hi: "कार कहाँ है", ml: "കാർ എവിടെ" },
  "Every day": { hi: "रोज़ का काम", ml: "ദിവസേന" },
};

const LangContext = createContext<{ lang: Lang; setLang: (l: Lang) => void }>({
  lang: "en",
  setLang: () => {},
});

const STORAGE_KEY = "fg-lang";

const CHANGE_EVENT = "fg-lang-change";

function subscribe(onChange: () => void) {
  window.addEventListener(CHANGE_EVENT, onChange);
  window.addEventListener("storage", onChange);
  return () => {
    window.removeEventListener(CHANGE_EVENT, onChange);
    window.removeEventListener("storage", onChange);
  };
}

function readLang(): Lang {
  const saved = localStorage.getItem(STORAGE_KEY);
  return saved === "hi" || saved === "ml" ? saved : "en";
}

export function LanguageProvider({ children }: { children: React.ReactNode }) {
  // The server always draws English; the browser switches to the saved choice.
  const lang = useSyncExternalStore(subscribe, readLang, () => "en" as Lang);

  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  const setLang = useCallback((l: Lang) => {
    localStorage.setItem(STORAGE_KEY, l);
    window.dispatchEvent(new Event(CHANGE_EVENT));
  }, []);

  return (
    <LangContext.Provider value={{ lang, setLang }}>
      {children}
    </LangContext.Provider>
  );
}

export function useLang() {
  return useContext(LangContext);
}

/** t("English text") returns the text in the chosen language, or English if there is no translation. */
export function useT() {
  const { lang } = useLang();
  return useCallback(
    (text: string) => {
      if (lang === "en") return text;
      return DICT[text]?.[lang] ?? text;
    },
    [lang],
  );
}

/** For server components: renders one translated string. */
export function T({ children }: { children: string }) {
  const t = useT();
  return <>{t(children)}</>;
}

export function LanguageSwitcher({ className = "" }: { className?: string }) {
  const { lang, setLang } = useLang();
  return (
    <div
      role="group"
      aria-label="Language"
      className={`inline-flex items-center rounded-full border border-input bg-card p-0.5 ${className}`}
    >
      {LANGS.map((l) => (
        <button
          key={l.code}
          type="button"
          onClick={() => setLang(l.code)}
          aria-pressed={lang === l.code}
          title={l.name}
          className={`rounded-full px-2.5 py-1 text-xs font-semibold transition-colors ${
            lang === l.code
              ? "bg-primary text-primary-foreground"
              : "text-muted-foreground hover:text-foreground"
          }`}
        >
          {l.label}
        </button>
      ))}
    </div>
  );
}
