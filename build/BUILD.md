# APK 빌드 (스케줄러 v1.1 템플릿 재사용)
```bash
java -jar apktool_2.4.1.jar d -f -o mc Scheduler_v1.1.apk
# apktool.yml: renameManifestPackage com.ryan.marketcal, versionCode/Name 올리기
# smali ReminderReceiver: com.ryan.marketcal.REMIND / MainActivity 베이스 URL: https://marketcal.app/
cp index.html mc/assets/index.html
rm -rf mc/build && java -jar apktool_2.4.1.jar b -o unsigned.apk mc
KS=marketcal.jks PW=<비밀번호> ALIAS=marketcal python3 pack_sign.py MarketCalendar_vX.apk unsigned.apk
```
업데이트 시 반드시 같은 marketcal.jks + versionCode 증가.
