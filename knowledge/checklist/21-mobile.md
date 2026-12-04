# 21. Если есть мобильное приложение (МОБ1–МОБ3)

> Необязательная группа: n/a, если мобильного приложения нет. Мобильное приложение — такой же клиент, как сайт: всё, что попало в сборку, достаётся из APK или IPA за минуты. Поэтому сервер проверяет всё сам (П, В), а секретов в сборке нет (К4). Актуально на 04.12.2026. Оглавление — [INDEX.md](INDEX.md).

### МОБ1 · Токены в защищённом хранилище, секретов нет в сборке · высоко
- **Должно быть:** токен входа хранится в Keychain (iOS) или Keystore (Android), а не в `AsyncStorage`, `SharedPreferences` или файле. В сборке нет секретных ключей: всё из `EXPO_PUBLIC_*`, `app.json`, `google-services.json` и `Info.plist` читается из файла приложения.
- **Как проверить:** агент: где хранится токен (`AsyncStorage.setItem`, `SharedPreferences`, `expo-secure-store`, `react-native-keychain`); поиск секретных префиксов (К4) в мобильном коде и конфигах.
- **Как исправить:** `expo-secure-store` или `react-native-keychain`; секретные вызовы — через свой сервер. Ключи Firebase и карт в сборке — публичные, но в консоли провайдера ограничены по пакету и подписи приложения.
- **Источник:** ACS: exploiting-insecure-data-storage-in-mobile, testing-mobile-api-authentication.

### МОБ2 · Ссылки в приложение (deep links) проверяют параметры · средне
- **Должно быть:** ссылку вида `myapp://reset?token=…` может перехватить другое приложение на телефоне, а вызвать с любыми параметрами — любой сайт. Для входа и сброса пароля — подтверждённые ссылки на своём домене: App Links (Android) и Universal Links (iOS). Параметры ссылки проверяются как ввод (В2) и без подтверждения пользователя ничего не делают (как ТГ13).
- **Как проверить:** агент: схемы и обработчики ссылок (`intent-filter`, `Linking.addEventListener`, маршруты `expo-router`) и что делается по параметрам; не открывает ли WebView адрес из ссылки. Человек: открываются `https://<домен>/.well-known/assetlinks.json` и `https://<домен>/.well-known/apple-app-site-association`.
- **Как исправить:** перевести вход и сброс на App Links / Universal Links (`android:autoVerify="true"`); в обработчике — проверка параметров на сервере; WebView открывает только свои адреса.
- **Источник:** ACS: exploiting-deeplink-vulnerabilities, testing-android-intents-for-vulnerabilities; https://developer.android.com/training/app-links, https://developer.apple.com/documentation/xcode/supporting-universal-links-in-your-app

### МОБ3 · Перед релизом — разбор сборки в MobSF · низко
- **Должно быть:** перед первым релизом и крупными обновлениями APK или IPA прогнан через MobSF: ключи в сборке, лишние разрешения, включённая отладка, незашифрованный трафик.
- **Как проверить:** человек: есть отчёт MobSF по последней сборке.
- **Как исправить:** ставит человек: `docker run -it --rm -p 8000:8000 opensecurity/mobile-security-framework-mobsf:latest`, открыть `http://localhost:8000` и загрузить свою сборку. Всё с пометкой high разобрать, ложные срабатывания отметить.
- **Источник:** ACS: performing-android-app-static-analysis-with-mobsf, conducting-mobile-app-penetration-test; https://github.com/MobSF/Mobile-Security-Framework-MobSF
