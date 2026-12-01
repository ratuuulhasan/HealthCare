# Full website review — 2 December 2026

## সিদ্ধান্ত

মূল directory UI ও স্থানীয় workflows কাজ করছে। তবে website এখনও production-ready নয়: real data, SMTP/bKash acceptance এবং hosting configuration বাকি। এই review সব ধরনের bug অনুপস্থিত থাকার নিশ্চয়তা নয়।

## Review-এ পাওয়া এবং ঠিক করা সমস্যা

1. **Appointment API response:** booking তৈরি হলেও serializer-এ saved object বসানো হচ্ছিল না; নতুন appointment ID/status/fee response-এ অনুপস্থিত থাকতে পারত। সংশোধন ও regression test হয়েছে।
2. **Hospital keyword search:** শুধু primary hospital দিয়ে খোঁজা যেত; chamber-এর hospital নাম keyword search-এ ছিল না। যুক্ত হয়েছে।
3. **Doctor fee card:** min/max fee থাকলেও শুধু minimum দেখাত। এখন range দেখায়; শূন্য fee-ও সঠিকভাবে দেখা যায়।
4. **Card density:** qualification-এর দীর্ঘ লেখা এবং বড় action strip card-কে অতিরিক্ত লম্বা করছিল। qualification/location preview সর্বোচ্চ দুই লাইন; পূর্ণ তথ্য profile-এ থাকে। Header, metadata, avatar ও footer spacing ছোট করা হয়েছে।
5. **অসম action row:** একটি card-এ দুই action, অন্যগুলোতে একটি ছিল। এখন প্রতিটি card-এ profile link এবং booking state একই জায়গায় আছে। চেম্বার, schedule ও consultation type থাকলেই booking link সক্রিয়; না থাকলে “বুকিং চালু নেই” দেখায়। Profile booking section-ও একই eligibility rule ব্যবহার করে।
6. **Empty qualifications:** qualification না থাকলে ফাঁকা paragraph আর তৈরি হয় না।

## যাচাইয়ের প্রমাণ

- **৫০টি repository test পাস করেছে**; Django system checks-এ zero issues।
- Sitemap-এর **৭২টি public destination** HTTP error ছাড়া খুলেছে।
- Header/footer ও গুরুত্বপূর্ণ page থেকে **৫১টি internal destination** যাচাইয়ে কোনো failure নেই।
- **১৯টি গুরুত্বপূর্ণ page × ৬টি viewport**: 1440, 1024, 768, 390, 360, 320px। Horizontal overflow, visible button text clipping, empty headings বা missing in-page anchors পাওয়া যায়নি।
- পৃথক interaction pass-এ menu, doctor/hospital search switching, query submission, list/grid, FAQ, invalid contact form এবং password visibility পাস করেছে। পুরোনো harness-এর console label “11 routes” হলেও route array-তে 16টি page ছিল।
- Real-browser isolated test-এ login, favorite, slot selection, booking, doctor confirmation, patient cancellation ও logout পাস করেছে। Email test backend ব্যবহার হয়েছে; বাস্তব email পাঠানো হয়নি।
- Card পরিবর্তনের পরে সব ৬টি card ছয়টি viewport-এ পুনরায় পরীক্ষা: প্রতিটিতে ঠিক দুই action/state; একটিতে booking enabled, পাঁচটিতে unavailable। Action text কাটেনি। Desktop/mobile screenshots visually reviewed। Desktop card heights প্রায় 275–302 CSS px; একই row-এর card height সমান।
- বর্তমান ছোট dataset-এ home 16 queries, doctor directory 14, hospital directory 6। এগুলো load-test ফল নয়।
- Development `check --deploy`-এ পাঁচটি প্রত্যাশিত warning: DEBUG, HTTPS redirect, HSTS ও secure cookies। Production endpoint-এর পরীক্ষা হয়নি।

## Card ও content-এ যা এখনও কম/বেশি আছে

| বিষয় | অবস্থা | প্রয়োজনীয় কাজ |
| --- | --- | --- |
| Qualification | কয়েকটি record-এ degree, designation ও প্রতিষ্ঠান একই field-এ মিশে আছে | Source অনুযায়ী আলাদা field-এ সাজানো; credentials অনুমান করে বদলানো নয় |
| সম্ভাব্য typo | একটি qualification শুরু হয়েছে “BBS” দিয়ে | মূল প্রমাণের সঙ্গে মিলিয়ে দেখা; স্বয়ংক্রিয়ভাবে MBBS করা হয়নি |
| Chamber/location | ৬ public doctor-এর ৫টির chamber ও structured location নেই | আসল address, schedule, contact যোগ করা |
| Consultation types | ৪ public doctor-এর তথ্য অনুপস্থিত | Clinic/video/telehealth সত্যতা অনুযায়ী নির্বাচন |
| Fee | কয়েকটিতে fee অনুপস্থিত | অনুমোদিত fee সংগ্রহ; fallback text বর্তমানে যথাযথ |
| Verification | ৬ public doctor-এর verification flag false | Credential review এবং approved বনাম verified publication policy ঠিক করা |
| Hospital cards | ২৬টির phone/email ও structured location অনুপস্থিত; homepage-এর অনেক card-এ 0 doctor | যোগাযোগ ও doctor affiliation reconcile করা |
| Duplicate candidates | ৩টি doctor-name group; homepage-এ কাছাকাছি/একই hospital display names চোখে পড়ে | আলাদা ব্যক্তি/branch নাকি duplicate যাচাই; blind merge নয় |
| Blog | কোনো published blog নেই; মোট ১৬টি draft article | অনুমোদিত লেখা প্রকাশ করা |
| Language | Public directory বাংলা; account/plan/operations-এর কিছু label ইংরেজি | পরের content polish-এ consistent বাংলা/দ্বিভাষিক labels |
| Preview notice | Footer-এ development preview notice আছে | Production data গ্রহণের পর notice বদলানো |

Card-এ সংক্ষিপ্ত preview ইচ্ছাকৃত; পুরো qualification profile-এ থাকে। Booking unavailable লেখা একটি data/configuration state—সক্রিয় booking-এর বিকল্প নয়।

## Reference design-এর সঙ্গে পার্থক্য

বর্তমান purple palette, hero, doctor cards ও directory structure reference-ভিত্তিক। কিন্তু supplied CLDoctor screenshot-এর হুবহু সব section নেই: partner-logo strip, city cards, statistics এবং testimonial carousel বর্তমানে নেই। এগুলো layout/content scope gap; ভুয়া partner, review বা সংখ্যা দিয়ে পূরণ করা হয়নি। Logo ও আসল content আলাদা হওয়ায় pixel-identical ফলও নয়।

## Live করার আগে অগ্রাধিকার

1. Doctor/chamber/hospital data ঠিক করা; যাচাই ও publication policy স্থির করা।
2. SMTP credentials, approved sender, scheduled mail worker এবং controlled inbox delivery পরীক্ষা।
3. bKash merchant-issued API contract/sandbox payment, cancellation ও timeout acceptance। কোড থাকলেও live payment এখনও চালু নয়।
4. Production HTTPS/domain, shared cache, server/process supervision ও monitoring।
5. Off-machine encrypted backup, retention এবং full media serving/restore rehearsal। Phase 12-এ স্থানীয় DB restore-এর 41 table count মিলেছে; সেটি production restore proof নয়।
6. Editorial content, image rights, প্রয়োজনীয় policy/contact pages এবং reference-এর বাকি section-এর final সিদ্ধান্ত।
7. Physical Android/iOS, Safari, keyboard/screen-reader ও বড় dataset/load review। Windows Chromium emulation অন্য device-এর font rendering নিশ্চিত করে না।

এই review-এ source record, verification flag বা public listing অনুমান করে বদলানো হয়নি। কোনো production deployment বা বাস্তব payment করা হয়নি। সংশোধনগুলো GitHub-এ পৃথক checkpoint হিসেবে push হয়েছে।
