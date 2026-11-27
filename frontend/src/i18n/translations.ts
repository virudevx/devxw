export type Language = 'en' | 'hi' | 'mr';

export const LANGUAGE_LABELS: Record<Language, string> = {
  en: 'English',
  hi: 'हिन्दी',
  mr: 'मराठी',
};

export interface Translations {
  appName: string;
  tagline: string;
  skipToContent: string;
  mockModeBadge: string;
  installApp: string;
  nav: {
    consent: string;
    profile: string;
    vault: string;
    mismatch: string;
    settings: string;
    signOut: string;
  };
  auth: {
    titleSignIn: string;
    titleSignUp: string;
    titleConfirm: string;
    subtitle: string;
    emailLabel: string;
    passwordLabel: string;
    codeLabel: string;
    signInBtn: string;
    signUpBtn: string;
    confirmBtn: string;
    switchToSignUp: string;
    switchToSignIn: string;
    demoQuickSignIn: string;
    mockAuthHint: string;
    passwordRules: string;
    checkEmailCode: string;
  };
  consent: {
    title: string;
    subtitle: string;
    versionLabel: string;
    whatWeStoreTitle: string;
    whatWeStoreItems: string[];
    whatWeNeverStoreTitle: string;
    whatWeNeverStoreItems: string[];
    whyWeStoreTitle: string;
    whyWeStoreBody: string;
    deleteAnytimeNote: string;
    checkboxLabel: string;
    acceptBtn: string;
    acceptedBadge: string;
  };
  profile: {
    title: string;
    subtitle: string;
    steps: string[];
    fullName: string;
    dob: string;
    gender: string;
    fatherName: string;
    motherName: string;
    email: string;
    mobile: string;
    category: string;
    annualIncome: string;
    domicileState: string;
    district: string;
    educationLevel: string;
    collegeName: string;
    courseName: string;
    academicYear: string;
    previousPct: string;
    bankName: string;
    ifscCode: string;
    bankLast4: string;
    bankLast4Hint: string;
    prevBtn: string;
    nextBtn: string;
    saveBtn: string;
    saving: string;
    savedBanner: string;
    genderOptions: string[];
    categoryOptions: string[];
    levelOptions: string[];
  };
  settings: {
    title: string;
    languageTitle: string;
    privacyTitle: string;
    privacyBody: string;
    consentStatus: string;
    dangerTitle: string;
    dangerBody: string;
    deleteAllBtn: string;
    confirmModalTitle: string;
    confirmModalBody: string;
    confirmDeleteBtn: string;
    cancelBtn: string;
    deletedSuccess: string;
  };
  vault: {
    title: string;
    subtitle: string;
    requiredSection: string;
    optionalSection: string;
    statusConfirmed: string;
    statusUnconfirmed: string;
    statusMissing: string;
    uploadCameraBtn: string;
    uploadFileBtn: string;
    uploading: string;
    reviewConfirmBtn: string;
    emptyState: string;
    retryBtn: string;
    confirmTitle: string;
    confirmSubtitle: string;
    aadhaarNotice: string;
    confirmSaveBtn: string;
    confirmSavedBanner: string;
    fieldLabels: Record<string, string>;
    docLabels: Record<string, string>;
  };
  mismatch: {
    title: string;
    subtitle: string;
    recheckBtn: string;
    readyBanner: string;
    blockedBanner: string;
    blockerLabel: string;
    warningLabel: string;
    okLabel: string;
    emptyState: string;
    retryBtn: string;
    docALabel: string;
    docBLabel: string;
    fixStepsTitle: string;
    officialLinksTitle: string;
  };
  common: {
    loading: string;
    errorPrefix: string;
  };
}

export const TRANSLATIONS: Record<Language, Translations> = {
  en: {
    appName: 'Yojana Saathi',
    tagline: 'Scholarship Companion — Prepare, Check & Track',
    skipToContent: 'Skip to main content',
    mockModeBadge: 'Demo Mock Mode',
    installApp: 'Install App',
    nav: {
      consent: 'Consent',
      profile: 'Profile',
      vault: 'Vault',
      mismatch: 'Mismatch',
      settings: 'Settings',
      signOut: 'Sign Out',
    },
    auth: {
      titleSignIn: 'Sign in to Yojana Saathi',
      titleSignUp: 'Create your student account',
      titleConfirm: 'Verify your email',
      subtitle: 'Catch document mismatches before you apply on MahaDBT or NSP.',
      emailLabel: 'Email Address',
      passwordLabel: 'Password',
      codeLabel: 'Verification Code (from email)',
      signInBtn: 'Sign In',
      signUpBtn: 'Create Account',
      confirmBtn: 'Verify & Continue',
      switchToSignUp: 'New student? Create an account',
      switchToSignIn: 'Already have an account? Sign in',
      demoQuickSignIn: 'Continue in Demo Mode (Mock Data)',
      mockAuthHint: 'Mock mode is active (VITE_USE_MOCKS=true). Sign in immediately or test the flow.',
      passwordRules: 'Minimum 8 characters with uppercase, lowercase, and a number.',
      checkEmailCode: 'Enter the 6-digit verification code sent to your email.',
    },
    consent: {
      title: 'Your Data & Consent',
      subtitle: 'Plain-language summary of what Yojana Saathi stores and why.',
      versionLabel: 'Consent Version',
      whatWeStoreTitle: 'What we store (encrypted in AWS)',
      whatWeStoreItems: [
        'Your student profile details (name, DOB, parents, category, income, college, course, bank IFSC & last 4 digits).',
        'Scholarship documents you upload (Income, Caste, Domicile, Marksheet) in a private KMS-encrypted vault.',
        'Application stage & mismatch reports so you can avoid rejections.',
      ],
      whatWeNeverStoreTitle: 'What we NEVER collect or store',
      whatWeNeverStoreItems: [
        'Never your MahaDBT/NSP passwords, OTPs, or CAPTCHAs.',
        'Never your full 12-digit Aadhaar number or Aadhaar card image (processed in memory only).',
      ],
      whyWeStoreTitle: 'Why we need this',
      whyWeStoreBody:
        'Only to match you with eligible scholarships, catch spelling or date mismatches before submission, and help you fill forms faster.',
      deleteAnytimeNote:
        'You are in control. You can permanently delete all your data anytime from Settings.',
      checkboxLabel: 'I understand and agree to this data usage for my scholarship applications (18+ / college student).',
      acceptBtn: 'Save Consent & Continue to Profile',
      acceptedBadge: 'Consent Recorded',
    },
    profile: {
      title: 'Student Profile Wizard',
      subtitle: 'Enter details exactly as printed on your official documents.',
      steps: ['Identity & Parents', 'Category & Income', 'College & Course', 'Bank Details'],
      fullName: 'Full Name (as per Aadhaar / Marksheet)',
      dob: 'Date of Birth',
      gender: 'Gender',
      fatherName: "Father's Full Name",
      motherName: "Mother's Full Name",
      email: 'Email Address',
      mobile: 'Mobile Number (10 digits)',
      category: 'Social / Caste Category',
      annualIncome: 'Annual Family Income (INR)',
      domicileState: 'Domicile State',
      district: 'Home District',
      educationLevel: 'Education Level',
      collegeName: 'College / Institution Name',
      courseName: 'Course / Degree Name',
      academicYear: 'Current Academic Year',
      previousPct: 'Previous Exam Percentage (%)',
      bankName: 'Bank Name',
      ifscCode: 'Bank IFSC Code',
      bankLast4: 'Bank Account Last 4 Digits',
      bankLast4Hint: 'We only store the last 4 digits here for your reference.',
      prevBtn: 'Back',
      nextBtn: 'Next Step',
      saveBtn: 'Save Profile',
      saving: 'Saving...',
      savedBanner: 'Profile saved securely!',
      genderOptions: ['Male', 'Female', 'Other'],
      categoryOptions: ['GENERAL', 'OBC', 'SC', 'ST', 'VJNT', 'SBC', 'EWS', 'SEBC'],
      levelOptions: ['UG', 'PG', 'Diploma', 'ITI', 'Class 11-12'],
    },
    settings: {
      title: 'Settings & Privacy Controls',
      languageTitle: 'App Language',
      privacyTitle: 'Privacy & Data Summary',
      privacyBody:
        'Your documents are encrypted with AWS KMS. Aadhaar images are never stored.',
      consentStatus: 'Active Consent Version',
      dangerTitle: 'Delete All My Data',
      dangerBody:
        'Permanently erase your profile, consent history, uploaded documents, application tracker records, and S3 files.',
      deleteAllBtn: 'Delete all my data',
      confirmModalTitle: 'Permanently delete everything?',
      confirmModalBody:
        'This calls DELETE /me and permanently deletes all your records from DynamoDB and S3. This cannot be undone.',
      confirmDeleteBtn: 'Yes, delete all my data',
      cancelBtn: 'Cancel',
      deletedSuccess: 'All your data has been permanently deleted.',
    },
    vault: {
      title: 'Document Vault & AI Reader',
      subtitle: 'Upload scholarship documents by camera or file, then verify what AI extracted.',
      requiredSection: 'Required Scholarship Documents',
      optionalSection: 'Optional Supporting Documents',
      statusConfirmed: 'Confirmed',
      statusUnconfirmed: 'Confirm Needed',
      statusMissing: 'Not Uploaded',
      uploadCameraBtn: 'Camera',
      uploadFileBtn: 'Choose File',
      uploading: 'Uploading & Reading...',
      reviewConfirmBtn: 'Confirm what we read',
      emptyState: 'No documents uploaded yet. Start with your Marksheet or Income Certificate.',
      retryBtn: 'Retry',
      confirmTitle: 'Confirm what we read',
      confirmSubtitle: 'Edit any field if AI misread a letter or date before saving.',
      aadhaarNotice:
        'Aadhaar Privacy Rule: We keep only your name, date of birth and last 4 digits, and delete the image.',
      confirmSaveBtn: 'Confirm & Save Fields',
      confirmSavedBanner: 'Document confirmed and saved!',
      fieldLabels: {
        name: 'Full Name',
        full_name: 'Full Name',
        father_name: "Father's Name",
        mother_name: "Mother's Name",
        date_of_birth: 'Date of Birth',
        last4_digits: 'Aadhaar Last 4 Digits',
        issuer: 'Issuing Authority / Board',
        issue_date: 'Issue Date',
        amount: 'Annual Income / Amount (INR)',
        validity: 'Valid Until',
        percentage: 'Percentage (%)',
        category: 'Caste Category',
        certificate_number: 'Certificate Number',
        state: 'State',
        district: 'District',
        account_holder_name: 'Account Holder Name',
        bank_name: 'Bank Name',
        ifsc_code: 'IFSC Code',
        account_last4: 'Account Last 4 Digits',
        aadhaar_seeded: 'Aadhaar Seeded (NPCI)',
        language: 'Document Language',
      },
      docLabels: {
        aadhaar_masked: 'Aadhaar Card (Masked / In-Memory)',
        marksheet_10: 'Class 10 Marksheet',
        marksheet_12: 'Class 12 Marksheet',
        income_cert: 'Family Income Certificate',
        caste_cert: 'Caste Certificate',
        domicile: 'Domicile Certificate',
        bank_passbook: 'Bank Passbook (First Page)',
        pan: 'PAN Card',
        admission_fee_receipt: 'College Admission / Fee Receipt',
      },
    },
    mismatch: {
      title: 'Cross-Document Mismatch Report',
      subtitle: 'Catch spelling, DOB, or certificate validity issues before applying.',
      recheckBtn: 'Re-run Mismatch Check',
      readyBanner: 'No blocking mismatches found across your confirmed documents.',
      blockedBanner: 'Fix BLOCKER mismatches before submitting on MahaDBT or NSP.',
      blockerLabel: 'BLOCKER',
      warningLabel: 'WARNING',
      okLabel: 'OK',
      emptyState: 'Confirm at least two documents in your Vault to run a cross-document check.',
      retryBtn: 'Retry',
      docALabel: 'Document A',
      docBLabel: 'Document B',
      fixStepsTitle: 'How to fix this',
      officialLinksTitle: 'Official Portal Links',
    },
    common: {
      loading: 'Loading...',
      errorPrefix: 'Error',
    },
  },
  hi: {
    appName: 'योजना साथी',
    tagline: 'छात्रवृत्ति साथी — तैयारी, जांच और ट्रैकिंग',
    skipToContent: 'मुख्य सामग्री पर जाएं',
    mockModeBadge: 'डेमो मॉक मोड',
    installApp: 'ऐप इंस्टॉल करें',
    nav: {
      consent: 'सहमति',
      profile: 'प्रोफ़ाइल',
      vault: 'दस्तावेज़',
      mismatch: 'जांच रिपोर्ट',
      settings: 'सेटिंग्स',
      signOut: 'साइन आउट',
    },
    auth: {
      titleSignIn: 'योजना साथी में साइन इन करें',
      titleSignUp: 'अपना छात्र खाता बनाएं',
      titleConfirm: 'अपना ईमेल सत्यापित करें',
      subtitle: 'MahaDBT या NSP पर आवेदन करने से पहले दस्तावेज़ों की गलतियाँ पकड़ें।',
      emailLabel: 'ईमेल पता',
      passwordLabel: 'पासवर्ड',
      codeLabel: 'सत्यापन कोड (ईमेल से)',
      signInBtn: 'साइन इन करें',
      signUpBtn: 'खाता बनाएं',
      confirmBtn: 'सत्यापित करें और आगे बढ़ें',
      switchToSignUp: 'नए छात्र हैं? खाता बनाएं',
      switchToSignIn: 'पहले से खाता है? साइन इन करें',
      demoQuickSignIn: 'डेमो मोड में जारी रखें (मॉक डेटा)',
      mockAuthHint: 'मॉक मोड सक्रिय है (VITE_USE_MOCKS=true)। सीधे साइन इन करें।',
      passwordRules: 'कम से कम 8 अक्षर, एक बड़ा अक्षर, छोटा अक्षर और एक अंक।',
      checkEmailCode: 'अपने ईमेल पर भेजा गया 6 अंकों का कोड दर्ज करें।',
    },
    consent: {
      title: 'आपका डेटा और सहमति',
      subtitle: 'सरल भाषा में जानें कि योजना साथी क्या और क्यों सहेजता है।',
      versionLabel: 'सहमति संस्करण',
      whatWeStoreTitle: 'हम क्या सहेजते हैं (AWS में एन्क्रिप्टेड)',
      whatWeStoreItems: [
        'आपकी छात्र प्रोफ़ाइल (नाम, जन्म तिथि, माता-पिता का नाम, श्रेणी, आय, कॉलेज, पाठ्यक्रम, बैंक IFSC और अंतिम 4 अंक)।',
        'आपके द्वारा अपलोड किए गए प्रमाणपत्र (आय, जाति, निवास, अंकसूची) निजी KMS-एन्क्रिप्टेड वॉल्ट में।',
        'आवेदन की स्थिति और दस्तावेज़ मिलान रिपोर्ट ताकि फॉर्म अस्वीकार न हो।',
      ],
      whatWeNeverStoreTitle: 'हम कभी क्या नहीं मांगते या सहेजते',
      whatWeNeverStoreItems: [
        'कभी भी आपके MahaDBT/NSP पासवर्ड, OTP या CAPTCHA नहीं।',
        'कभी भी आपका पूरा 12 अंकों का आधार नंबर या आधार फोटो नहीं (केवल मेमोरी में प्रोसेस)।',
      ],
      whyWeStoreTitle: 'हमें इसकी आवश्यकता क्यों है',
      whyWeStoreBody:
        'केवल सही छात्रवृत्ति खोजने, आवेदन से पहले नाम/तिथि की गलतियाँ पकड़ने और फॉर्म भरने में मदद करने के लिए।',
      deleteAnytimeNote:
        'पूरा नियंत्रण आपका है। आप सेटिंग्स से कभी भी अपना पूरा डेटा स्थायी रूप से हटा सकते हैं।',
      checkboxLabel: 'मैं अपनी छात्रवृत्ति आवेदन सहायता के लिए इस डेटा उपयोग से सहमत हूँ (18+ / कॉलेज छात्र)।',
      acceptBtn: 'सहमति सहेजें और प्रोफ़ाइल पर जाएं',
      acceptedBadge: 'सहमति दर्ज की गई',
    },
    profile: {
      title: 'छात्र प्रोफ़ाइल विज़ार्ड',
      subtitle: 'विवरण बिल्कुल अपने सरकारी दस्तावेज़ों के अनुसार भरें।',
      steps: ['पहचान और माता-पिता', 'श्रेणी और आय', 'कॉलेज और कोर्स', 'बैंक विवरण'],
      fullName: 'पूरा नाम (आधार / मार्कशीट के अनुसार)',
      dob: 'जन्म तिथि',
      gender: 'लिंग',
      fatherName: 'पिता का पूरा नाम',
      motherName: 'माता का पूरा नाम',
      email: 'ईमेल पता',
      mobile: 'मोबाइल नंबर (10 अंक)',
      category: 'जाति / सामाजिक श्रेणी',
      annualIncome: 'वार्षिक पारिवारिक आय (₹)',
      domicileState: 'निवास राज्य',
      district: 'गृह जिला',
      educationLevel: 'शिक्षा स्तर',
      collegeName: 'कॉलेज / संस्थान का नाम',
      courseName: 'कोर्स / डिग्री का नाम',
      academicYear: 'वर्तमान शैक्षणिक वर्ष',
      previousPct: 'पिछली परीक्षा का प्रतिशत (%)',
      bankName: 'बैंक का नाम',
      ifscCode: 'बैंक IFSC कोड',
      bankLast4: 'बैंक खाते के अंतिम 4 अंक',
      bankLast4Hint: 'हम संदर्भ के लिए केवल अंतिम 4 अंक सहेजते हैं।',
      prevBtn: 'पिछला',
      nextBtn: 'अगला चरण',
      saveBtn: 'प्रोफ़ाइल सहेजें',
      saving: 'सहेजा जा रहा है...',
      savedBanner: 'प्रोफ़ाइल सुरक्षित रूप से सहेजी गई!',
      genderOptions: ['Male', 'Female', 'Other'],
      categoryOptions: ['GENERAL', 'OBC', 'SC', 'ST', 'VJNT', 'SBC', 'EWS', 'SEBC'],
      levelOptions: ['UG', 'PG', 'Diploma', 'ITI', 'Class 11-12'],
    },
    settings: {
      title: 'सेटिंग्स और गोपनीयता',
      languageTitle: 'ऐप की भाषा',
      privacyTitle: 'गोपनीयता और डेटा सारांश',
      privacyBody:
        'आपके दस्तावेज़ AWS KMS से सुरक्षित हैं। आधार की छवि कभी सहेजी नहीं जाती।',
      consentStatus: 'सक्रिय सहमति संस्करण',
      dangerTitle: 'मेरा सारा डेटा हटाएं',
      dangerBody:
        'आपकी प्रोफ़ाइल, सहमति इतिहास, अपलोड किए गए दस्तावेज़, आवेदन रिकॉर्ड और S3 फ़ाइलें स्थायी रूप से हटाएं।',
      deleteAllBtn: 'मेरा सारा डेटा हटाएं',
      confirmModalTitle: 'क्या सब कुछ स्थायी रूप से हटाएं?',
      confirmModalBody:
        'यह DELETE /me चलाता है और DynamoDB तथा S3 से आपका पूरा डेटा हटा देता है। इसे वापस नहीं लाया जा सकता।',
      confirmDeleteBtn: 'हाँ, मेरा सारा डेटा हटाएं',
      cancelBtn: 'रद्द करें',
      deletedSuccess: 'आपका सारा डेटा स्थायी रूप से हटा दिया गया है।',
    },
    vault: {
      title: 'दस्तावेज़ वॉल्ट और AI रीडर',
      subtitle: 'कैमरे या फ़ाइल से दस्तावेज़ अपलोड करें और AI द्वारा पढ़े गए विवरण की पुष्टि करें।',
      requiredSection: 'आवश्यक छात्रवृत्ति दस्तावेज़',
      optionalSection: 'वैकल्पिक सहायक दस्तावेज़',
      statusConfirmed: 'पुष्ट (Confirmed)',
      statusUnconfirmed: 'पुष्टि आवश्यक',
      statusMissing: 'अपलोड नहीं हुआ',
      uploadCameraBtn: 'कैमरा',
      uploadFileBtn: 'फ़ाइल चुनें',
      uploading: 'अपलोड और पढ़ा जा रहा है...',
      reviewConfirmBtn: 'पढ़े गए विवरण की पुष्टि करें',
      emptyState: 'अभी तक कोई दस्तावेज़ अपलोड नहीं हुआ है। मार्कशीट या आय प्रमाणपत्र से शुरू करें।',
      retryBtn: 'पुनः प्रयास करें',
      confirmTitle: 'पढ़े गए विवरण की पुष्टि करें',
      confirmSubtitle: 'यदि AI ने कोई अक्षर या तिथि गलत पढ़ी हो, तो सहेजने से पहले सुधारें।',
      aadhaarNotice:
        'आधार गोपनीयता नियम: हम केवल आपका नाम, जन्म तिथि और अंतिम 4 अंक रखते हैं, और छवि को तुरंत हटा देते हैं।',
      confirmSaveBtn: 'पुष्टि करें और सहेजें',
      confirmSavedBanner: 'दस्तावेज़ की पुष्टि और बचत हो गई!',
      fieldLabels: {
        name: 'पूरा नाम',
        full_name: 'पूरा नाम',
        father_name: 'पिता का नाम',
        mother_name: 'माता का नाम',
        date_of_birth: 'जन्म तिथि',
        last4_digits: 'आधार के अंतिम 4 अंक',
        issuer: 'जारीकर्ता प्राधिकारी / बोर्ड',
        issue_date: 'जारी करने की तिथि',
        amount: 'वार्षिक आय / राशि (₹)',
        validity: 'वैधता तिथि',
        percentage: 'प्रतिशत (%)',
        category: 'जाति श्रेणी',
        certificate_number: 'प्रमाणपत्र संख्या',
        state: 'राज्य',
        district: 'जिला',
        account_holder_name: 'खाताधारक का नाम',
        bank_name: 'बैंक का नाम',
        ifsc_code: 'IFSC कोड',
        account_last4: 'खाते के अंतिम 4 अंक',
        aadhaar_seeded: 'आधार सीडेड (NPCI)',
        language: 'दस्तावेज़ की भाषा',
      },
      docLabels: {
        aadhaar_masked: 'आधार कार्ड (मास्क्ड / इन-मेमोरी)',
        marksheet_10: 'कक्षा 10 की मार्कशीट',
        marksheet_12: 'कक्षा 12 की मार्कशीट',
        income_cert: 'पारिवारिक आय प्रमाणपत्र',
        caste_cert: 'जाति प्रमाणपत्र',
        domicile: 'निवास प्रमाणपत्र',
        bank_passbook: 'बैंक पासबुक (पहला पृष्ठ)',
        pan: 'पैन कार्ड',
        admission_fee_receipt: 'कॉलेज प्रवेश / शुल्क रसीद',
      },
    },
    mismatch: {
      title: 'दस्तावेज़ मिलान (Mismatch) रिपोर्ट',
      subtitle: 'आवेदन करने से पहले नाम, जन्म तिथि या प्रमाणपत्र वैधता की त्रुटियाँ पकड़ें।',
      recheckBtn: 'फिर से जांच करें',
      readyBanner: 'आपके पुष्ट दस्तावेज़ों में कोई गंभीर त्रुटि नहीं मिली।',
      blockedBanner: 'MahaDBT या NSP पर जमा करने से पहले BLOCKER त्रुटियाँ सुधारें।',
      blockerLabel: 'BLOCKER (रोक)',
      warningLabel: 'WARNING (चेतावनी)',
      okLabel: 'OK (सही)',
      emptyState: 'मिलान जांच के लिए वॉल्ट में कम से कम दो दस्तावेज़ों की पुष्टि करें।',
      retryBtn: 'पुनः प्रयास करें',
      docALabel: 'दस्तावेज़ A',
      docBLabel: 'दस्तावेज़ B',
      fixStepsTitle: 'इसे कैसे सुधारें',
      officialLinksTitle: 'आधिकारिक पोर्टल लिंक',
    },
    common: {
      loading: 'लोड हो रहा है...',
      errorPrefix: 'त्रुटि',
    },
  },
  mr: {
    appName: 'योजना साथी',
    tagline: 'शिष्यवृत्ती मदतनीस — तयारी, तपासणी आणि ट्रॅकिंग',
    skipToContent: 'मुख्य मजकुराकडे जा',
    mockModeBadge: 'डेमो मॉक मोड',
    installApp: 'अॅप इन्स्टॉल करा',
    nav: {
      consent: 'संमती',
      profile: 'प्रोफाइल',
      vault: 'कागदपत्रे',
      mismatch: 'तपासणी अहवाल',
      settings: 'सेटिंग्ज',
      signOut: 'बाहेर पडा',
    },
    auth: {
      titleSignIn: 'योजना साथीमध्ये साइन इन करा',
      titleSignUp: 'विद्यार्थी खाते तयार करा',
      titleConfirm: 'तुमचा ईमेल पडताळा',
      subtitle: 'MahaDBT किंवा NSP वर अर्ज करण्यापूर्वी कागदपत्रांतील चुका शोधा.',
      emailLabel: 'ईमेल पत्ता',
      passwordLabel: 'पासवर्ड',
      codeLabel: 'पडताळणी कोड (ईमेलमधील)',
      signInBtn: 'साइन इन करा',
      signUpBtn: 'खाते तयार करा',
      confirmBtn: 'पडताळा आणि पुढे जा',
      switchToSignUp: 'नवीन विद्यार्थी? खाते तयार करा',
      switchToSignIn: 'आधीच खाते आहे? साइन इन करा',
      demoQuickSignIn: 'डेमो मोडमध्ये पुढे जा (मॉक डेटा)',
      mockAuthHint: 'मॉक मोड सुरू आहे (VITE_USE_MOCKS=true). थेट साइन इन करा.',
      passwordRules: 'किमान ८ अक्षरे, मोठे अक्षर, छोटे अक्षर आणि अंक आवश्यक.',
      checkEmailCode: 'तुमच्या ईमेलवर आलेला ६-अंकी कोड टाका.',
    },
    consent: {
      title: 'तुमचा डेटा आणि संमती',
      subtitle: 'योजना साथी काय आणि का साठवते याची सोपी माहिती.',
      versionLabel: 'संमती आवृत्ती',
      whatWeStoreTitle: 'आम्ही काय साठवतो (AWS मध्ये एन्क्रिप्टेड)',
      whatWeStoreItems: [
        'तुमची विद्यार्थी माहिती (नाव, जन्मतारीख, आई-वडिलांचे नाव, प्रवर्ग, उत्पन्न, कॉलेज, अभ्यासक्रम, बँक IFSC व शेवटचे ४ अंक).',
        'तुम्ही अपलोड केलेली प्रमाणपत्रे (उत्पन्न, जात, अधिवास, गुणपत्रिका) खाजगी KMS-एन्क्रिप्टेड व्हॉल्टमध्ये.',
        'अर्जाची स्थिती आणि दस्तऐवज विसंगती अहवाल जेणेकरून अर्ज नाकारला जाऊ नये.',
      ],
      whatWeNeverStoreTitle: 'आम्ही कधीही काय घेत नाही किंवा साठवत नाही',
      whatWeNeverStoreItems: [
        'कधीही तुमचे MahaDBT/NSP पासवर्ड, OTP किंवा CAPTCHA नाही.',
        'कधीही तुमचा पूर्ण १२-अंकी आधार क्रमांक किंवा आधार फोटो नाही (फक्त तात्पुरत्या मेमरीमध्ये प्रक्रिया).',
      ],
      whyWeStoreTitle: 'आम्हाला हे का लागते',
      whyWeStoreBody:
        'फक्त योग्य शिष्यवृत्ती शोधण्यासाठी, अर्ज करण्यापूर्वी नावातील/तारखेतील चुका पकडण्यासाठी आणि फॉर्म भरण्यात मदत करण्यासाठी.',
      deleteAnytimeNote:
        'संपूर्ण नियंत्रण तुमचे आहे. सेटिंग्जमधून तुम्ही तुमचा सर्व डेटा कधीही कायमचा हटवू शकता.',
      checkboxLabel: 'माझ्या शिष्यवृत्ती अर्जासाठी या डेटा वापरास माझी संमती आहे (१८+ / कॉलेज विद्यार्थी).',
      acceptBtn: 'संमती जतन करा आणि प्रोफाइलवर जा',
      acceptedBadge: 'संमती नोंदवली',
    },
    profile: {
      title: 'विद्यार्थी प्रोफाइल विझार्ड',
      subtitle: 'तुमच्या अधिकृत कागदपत्रांप्रमाणेच अचूक माहिती भरा.',
      steps: ['ओळख आणि पालक', 'प्रवर्ग आणि उत्पन्न', 'कॉलेज आणि अभ्यासक्रम', 'बँक तपशील'],
      fullName: 'पूर्ण नाव (आधार / गुणपत्रिकेनुसार)',
      dob: 'जन्मतारीख',
      gender: 'लिंग',
      fatherName: 'वडिलांचे पूर्ण नाव',
      motherName: 'आईचे पूर्ण नाव',
      email: 'ईमेल पत्ता',
      mobile: 'मोबाईल नंबर (१० अंक)',
      category: 'सामाजिक / जात प्रवर्ग',
      annualIncome: 'वार्षिक कौटुंबिक उत्पन्न (₹)',
      domicileState: 'अधिवास राज्य',
      district: 'मूळ जिल्हा',
      educationLevel: 'शिक्षण स्तर',
      collegeName: 'महाविद्यालय / संस्थेचे नाव',
      courseName: 'अभ्यासक्रम / पदवी',
      academicYear: 'सध्याचे शैक्षणिक वर्ष',
      previousPct: 'मागील परीक्षेची टक्केवारी (%)',
      bankName: 'बँकेचे नाव',
      ifscCode: 'बँक IFSC कोड',
      bankLast4: 'बँक खात्याचे शेवटचे ४ अंक',
      bankLast4Hint: 'येथे फक्त संदर्भासाठी शेवटचे ४ अंक जतन केले जातात.',
      prevBtn: 'मागे',
      nextBtn: 'पुढील टप्पा',
      saveBtn: 'प्रोफाइल जतन करा',
      saving: 'जतन करत आहे...',
      savedBanner: 'प्रोफाइल सुरक्षितपणे जतन झाले!',
      genderOptions: ['Male', 'Female', 'Other'],
      categoryOptions: ['GENERAL', 'OBC', 'SC', 'ST', 'VJNT', 'SBC', 'EWS', 'SEBC'],
      levelOptions: ['UG', 'PG', 'Diploma', 'ITI', 'Class 11-12'],
    },
    settings: {
      title: 'सेटिंग्ज आणि गोपनीयता',
      languageTitle: 'अॅपची भाषा',
      privacyTitle: 'गोपनीयता आणि डेटा सारांश',
      privacyBody:
        'तुमची कागदपत्रे AWS KMS द्वारे सुरक्षित आहेत. आधार फोटो कधीही जतन केला जात नाही.',
      consentStatus: 'सक्रिय संमती आवृत्ती',
      dangerTitle: 'माझा सर्व डेटा हटवा',
      dangerBody:
        'तुमची प्रोफाइल, संमती इतिहास, कागदपत्रे, अर्ज नोंदी आणि S3 फाइल्स कायमच्या हटवा.',
      deleteAllBtn: 'माझा सर्व डेटा हटवा',
      confirmModalTitle: 'सर्व डेटा कायमचा हटवायचा का?',
      confirmModalBody:
        'हे DELETE /me चालवते आणि DynamoDB व S3 मधून तुमचा सर्व डेटा कायमचा हटवते. ही क्रिया पूर्ववत करता येत नाही.',
      confirmDeleteBtn: 'होय, माझा सर्व डेटा हटवा',
      cancelBtn: 'रद्द करा',
      deletedSuccess: 'तुमचा सर्व डेटा कायमचा हटवला गेला आहे.',
    },
    vault: {
      title: 'कागदपत्र व्हॉल्ट आणि AI वाचक',
      subtitle: 'कॅमेरा किंवा फाइलद्वारे कागदपत्रे अपलोड करा आणि AI ने वाचलेली माहिती तपासा.',
      requiredSection: 'आवश्यक शिष्यवृत्ती कागदपत्रे',
      optionalSection: 'पर्यायी पूरक कागदपत्रे',
      statusConfirmed: 'निश्चित (Confirmed)',
      statusUnconfirmed: 'तपासणी बाकी',
      statusMissing: 'अपलोड केलेले नाही',
      uploadCameraBtn: 'कॅमेरा',
      uploadFileBtn: 'फाइल निवडा',
      uploading: 'अपलोड व वाचन सुरू आहे...',
      reviewConfirmBtn: 'वाचलेला तपशील तपासा',
      emptyState: 'अद्याप कोणतेही कागदपत्र अपलोड केलेले नाही. गुणपत्रिका किंवा उत्पन्न दाखल्याने सुरुवात करा.',
      retryBtn: 'पुन्हा प्रयत्न करा',
      confirmTitle: 'आम्ही वाचलेला तपशील निश्चित करा',
      confirmSubtitle: 'AI ने नाव किंवा तारीख चुकीची वाचल्यास जतन करण्यापूर्वी दुरुस्त करा.',
      aadhaarNotice:
        'आधार गोपनीयता नियम: आम्ही फक्त तुमचे नाव, जन्मतारीख आणि शेवटचे ४ अंक ठेवतो आणि फोटो लगेच हटवतो.',
      confirmSaveBtn: 'निश्चित करा आणि जतन करा',
      confirmSavedBanner: 'कागदपत्र निश्चित करून जतन केले!',
      fieldLabels: {
        name: 'पूर्ण नाव',
        full_name: 'पूर्ण नाव',
        father_name: 'वडिलांचे नाव',
        mother_name: 'आईचे नाव',
        date_of_birth: 'जन्मतारीख',
        last4_digits: 'आधारचे शेवटचे ४ अंक',
        issuer: 'जारी करणारे प्राधिकरण / मंडळ',
        issue_date: 'जारी दिनांक',
        amount: 'वार्षिक उत्पन्न / रक्कम (₹)',
        validity: 'वैधता दिनांक',
        percentage: 'टक्केवारी (%)',
        category: 'जात प्रवर्ग',
        certificate_number: 'प्रमाणपत्र क्रमांक',
        state: 'राज्य',
        district: 'जिल्हा',
        account_holder_name: 'खातेधारकाचे नाव',
        bank_name: 'बँकेचे नाव',
        ifsc_code: 'IFSC कोड',
        account_last4: 'खात्याचे शेवटचे ४ अंक',
        aadhaar_seeded: 'आधार सीडेड (NPCI)',
        language: 'कागदपत्राची भाषा',
      },
      docLabels: {
        aadhaar_masked: 'आधार कार्ड (मास्क्ड / इन-मेमरी)',
        marksheet_10: '१० वी गुणपत्रिका',
        marksheet_12: '१२ वी गुणपत्रिका',
        income_cert: 'कौटुंबिक उत्पन्न दाखला',
        caste_cert: 'जात प्रमाणपत्र',
        domicile: 'अधिवास प्रमाणपत्र',
        bank_passbook: 'बँक पासबुक (पहिले पान)',
        pan: 'पॅन कार्ड',
        admission_fee_receipt: 'कॉलेज प्रवेश / फी पावती',
      },
    },
    mismatch: {
      title: 'कागदपत्र विसंगती (Mismatch) अहवाल',
      subtitle: 'अर्ज करण्यापूर्वी नाव, जन्मतारीख किंवा दाखल्याच्या वैधतेतील चुका ओळखा.',
      recheckBtn: 'पुन्हा तपासणी करा',
      readyBanner: 'तुमच्या निश्चित कागदपत्रांमध्ये कोणतीही अडथळा आणणारी चूक आढळली नाही.',
      blockedBanner: 'MahaDBT किंवा NSP वर सबमिट करण्यापूर्वी BLOCKER चुका दुरुस्त करा.',
      blockerLabel: 'BLOCKER (अडथळा)',
      warningLabel: 'WARNING (इशारा)',
      okLabel: 'OK (योग्य)',
      emptyState: 'तपासणीसाठी व्हॉल्टमध्ये किमान दोन कागदपत्रे निश्चित करा.',
      retryBtn: 'पुन्हा प्रयत्न करा',
      docALabel: 'कागदपत्र A',
      docBLabel: 'कागदपत्र B',
      fixStepsTitle: 'हे कसे दुरुस्त करावे',
      officialLinksTitle: 'अधिकृत पोर्टल दुवे',
    },
    common: {
      loading: 'लोड होत आहे...',
      errorPrefix: 'त्रुटी',
    },
  },
};
