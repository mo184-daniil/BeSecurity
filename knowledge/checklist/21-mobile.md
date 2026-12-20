# 21. If you have a mobile app (МОБ1–МОБ3)

> Optional group: n/a if there is no mobile app. A mobile app is a client just like a website: everything that got into the build can be pulled out of the APK or IPA in minutes. So the server checks everything itself (П, В), and there are no secrets in the build (К4). Current as of 04.12.2026. Contents — [INDEX.md](INDEX.md).

### МОБ1 · Tokens in secure storage, no secrets in the build · высоко
- **Must be:** the sign-in token is stored in Keychain (iOS) or Keystore (Android), not in `AsyncStorage`, `SharedPreferences` or a file. The build has no secret keys: everything from `EXPO_PUBLIC_*`, `app.json`, `google-services.json` and `Info.plist` can be read from the app file.
- **How to check:** agent: where the token is stored (`AsyncStorage.setItem`, `SharedPreferences`, `expo-secure-store`, `react-native-keychain`); search for secret prefixes (К4) in the mobile code and configs.
- **How to fix:** `expo-secure-store` or `react-native-keychain`; secret calls — through your own server. Firebase and maps keys in the build are public, but in the provider's console they are restricted to the app's package and signature.
- **Source:** ACS: exploiting-insecure-data-storage-in-mobile, testing-mobile-api-authentication.

### МОБ2 · Links into the app (deep links) validate their parameters · средне
- **Must be:** a link like `myapp://reset?token=…` can be intercepted by another app on the phone, and any website can call it with any parameters. For sign-in and password reset — verified links on your own domain: App Links (Android) and Universal Links (iOS). Link parameters are validated like input (В2) and do nothing without the user's confirmation (as ТГ13).
- **How to check:** agent: link schemes and handlers (`intent-filter`, `Linking.addEventListener`, `expo-router` routes) and what is done based on the parameters; whether a WebView opens a URL from the link. Person: `https://<домен>/.well-known/assetlinks.json` and `https://<домен>/.well-known/apple-app-site-association` open.
- **How to fix:** move sign-in and reset to App Links / Universal Links (`android:autoVerify="true"`); in the handler — check the parameters on the server; the WebView opens only your own URLs.
- **Source:** ACS: exploiting-deeplink-vulnerabilities, testing-android-intents-for-vulnerabilities; https://developer.android.com/training/app-links, https://developer.apple.com/documentation/xcode/supporting-universal-links-in-your-app

### МОБ3 · Before a release — analyse the build in MobSF · низко
- **Must be:** before the first release and before major updates, the APK or IPA is run through MobSF: keys in the build, unnecessary permissions, debugging turned on, unencrypted traffic.
- **How to check:** person: there is a MobSF report for the latest build.
- **How to fix:** the person installs it: `docker run -it --rm -p 8000:8000 opensecurity/mobile-security-framework-mobsf:latest`, open `http://localhost:8000` and upload your build. Go through everything marked high, mark false positives.
- **Source:** ACS: performing-android-app-static-analysis-with-mobsf, conducting-mobile-app-penetration-test; https://github.com/MobSF/Mobile-Security-Framework-MobSF
