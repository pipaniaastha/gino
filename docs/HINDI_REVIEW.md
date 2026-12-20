# Hindi review list

Every Hindi text a user can see, 301 in all, with its English. Copied from the code on 19 December 2026; no. 165 was then changed to Astha's wording, and the texts from no. 186 on were added on 20 December. Rows marked "(removed)" are no longer in the app. `{n}`, `{name}`, `{age}`, `{from}`, `{to}`, `{time}`, `{zone}` and `{cutoff}` are filled in by the app.

To change one, give its number and the new Hindi.

**Look at these first.** They matter most for safety: the results and danger signs ("App: Result"), the push alert and the alert email.

**Possible problem, not changed:**

- `bad_mode` contains the English words "ghar" and "asha". Users should never see it, because the app always sends a valid mode.

## App: Every page

From `web/strings.js`.

| # | Hindi | English | Key |
| --- | --- | --- | --- |
| 1 | सीधे मुख्य भाग पर जाएँ | Skip to main content | `skip` |
| 2 | सेटिंग | Settings | `settings` |
| 3 | भाषा | Language | `language` |
| 4 | वापस | Back | `back` |
| 5 | GINO साँसें गिनने में मदद करता है। यह बीमारी की पहचान नहीं करता। चिंता हो तो स्वास्थ्य केंद्र जाएँ। | GINO helps count breaths. It does not diagnose. If worried, go to a health facility. | `footer` |
| 6 | एक समस्या है | There is a problem | `problem` |
| 7 | फिर से कोशिश करें | Try again | `try_again` |
| 8 | शुरुआत पर जाएँ | Go to start | `go_home` |
| 9 | खुल रहा है… | Loading… | `loading` |
| 10 | रिकॉर्ड | Record | `step_record` |
| 11 | गिनती | Count | `step_count` |
| 12 | नतीजा | Result | `step_result` |
| 13 | चरण {n} / 3 | Step {n} of 3 | `step_status` |

## App: Home

From `web/strings.js`.

| # | Hindi | English | Key |
| --- | --- | --- | --- |
| 14 | बच्चे की साँसें गिनें | Count a child's breaths | `home_title` |
| 15 | 60 सेकंड का वीडियो। 5 साल से छोटे बच्चों के लिए। | A 60-second video. For children under 5. | `home_lead` |
| 16 | आप कौन हैं? | Who is using GINO? | `who` |
| 17 | घर पर | Ghar mode | `ghar` |
| 18 | माता-पिता और परिवार | Parents and family at home | `ghar_sub` |
| 19 | आशा | ASHA mode | `asha` |
| 20 | स्वास्थ्य कार्यकर्ता | Health workers | `asha_sub` |
| 21 | नमस्ते, {name} | Hello, {name} | `hello` |
| 22 | परिवार स्क्रीन | Family screen | `family_link` |
| 23 | दूसरे फ़ोन पर अलर्ट पाएँ | Get an alert on another phone | `family_link_sub` |
| 24 | वीडियो सिर्फ़ गिनती के लिए है। गिनती के बाद मिटा दिया जाता है। | The video is only used to count. It is deleted after counting. | `privacy` |

## App: Settings

From `web/strings.js`.

| # | Hindi | English | Key |
| --- | --- | --- | --- |
| 25 | नाम सिर्फ़ इसी फ़ोन पर रहते हैं। | Names stay on this phone only. | `settings_lead` |
| 26 | माता-पिता | Parent | `parent_group` |
| 27 | आशा कार्यकर्ता | ASHA worker | `asha_group` |
| 28 | नाम | Name | `name` |
| 29 | ईमेल | Email | `email` |
| 30 | इस फ़ोन पर घर की जाँच में तेज़ साँस मिले, तो अलर्ट इस पते पर जाएगा। | If a home check on this phone finds fast breathing, an alert goes to this address. | `email_hint` |
| 31 | गाँव | Village | `village` |
| 32 | ज़रूरी नहीं। पहली विज़िट में यही गाँव पहले से लिखा मिलेगा। | Optional. Filled in for you on the first visit. | `village_hint` |
| 33 | सेव करें | Save | `save` |
| 34 | सेव हो गया | Saved | `saved` |
| 35 | इस फ़ोन पर सेव नहीं हो सका। पेज बंद होने तक ही याद रहेगा। | This phone did not allow saving. It is remembered only until you close the page. | `saved_session` |
| 36 | सही ईमेल पता लिखें, जैसे naam@example.com | Enter a valid email address, like name@example.com | `bad_email` |
| 37 | सेटिंग सेव हो गई, पर ईमेल अलर्ट चालू नहीं हुआ। | Settings are saved, but email alerts could not be turned on. | `subscribe_failed` |

## App: Record: set-up

From `web/strings.js`.

| # | Hindi | English | Key |
| --- | --- | --- | --- |
| 38 | बच्चे की उम्र कितनी है? | How old is the child? | `age_title` |
| 39 | उम्र, पूरे महीनों में | Age in completed months | `age_label` |
| 40 | 0 से 59 महीने। 1 साल = 12 महीने। | 0 to 59 months. 1 year = 12 months. | `age_hint` |
| 41 | महीने | months | `months` |
| 42 | एक महीना बढ़ाएँ | One month more | `older` |
| 43 | एक महीना घटाएँ | One month less | `younger` |
| 44 | 0 से 59 के बीच पूरी संख्या लिखें | Enter a whole number from 0 to 59 | `bad_age` |
| 45 | रिकॉर्ड करने से पहले | Before you record | `before` |
| 46 | फ़ोन को स्टैंड पर या स्थिर रखें | Phone on a stand, or kept steady | `tip_stand` |
| 47 | छाती और पेट साफ़ दिखें | Chest and belly clearly visible | `tip_chest` |
| 48 | बच्चा शांत हो, रोशनी अच्छी हो | Child calm, in good light | `tip_light` |
| 49 | कैमरा खोलें | Open camera | `open_camera` |
| 50 | फ़ोन के कैमरे से रिकॉर्ड करें | Record with the phone camera | `phone_camera` |
| 51 | इस पते पर लाइव कैमरा नहीं खुल सकता। फ़ोन के कैमरे से कम से कम 60 सेकंड रिकॉर्ड करें। | The live camera cannot open on this address. Use the phone camera and record at least 60 seconds. | `phone_camera_hint` |
| 52 | वीडियो फ़ाइल चुनें | Upload a video file | `upload_file` |
| 53 | (removed) | (removed) | `no_village` |
| 54 | यह फ़ाइल बहुत बड़ी है। 100 MB से छोटा वीडियो चुनें। | This file is too large. Choose a video under 100 MB. | `file_big` |
| 55 | यह वीडियो फ़ाइल नहीं है। कोई वीडियो चुनें। | This is not a video file. Choose a video. | `file_type` |

## App: Record: camera

From `web/strings.js`.

| # | Hindi | English | Key |
| --- | --- | --- | --- |
| 56 | वीडियो रिकॉर्ड करें | Record the video | `camera_title` |
| 57 | छाती और पेट इस बॉक्स में रखें | Keep chest and belly in the box | `box` |
| 58 | बहुत अंधेरा है। रोशनी बढ़ाएँ। | Too dark. Add more light. | `dark` |
| 59 | 60 सेकंड रिकॉर्ड करें | Record 60 seconds | `start` |
| 60 | रोकें और फिर से शुरू करें | Stop and start over | `stop` |
| 61 | तैयार रहें… फ़ोन न छुएँ | Get ready… do not touch the phone | `ready` |
| 62 | रिकॉर्ड हो रहा है। फ़ोन न हिलाएँ। | Recording. Keep the phone still. | `recording` |
| 63 | फ़ोन को स्टैंड पर रखें, फिर शुरू करें। | Put the phone on a stand, then start. | `hold` |
| 64 | सेकंड | seconds | `seconds` |
| 65 | कैमरा खुल रहा है… | Opening the camera… | `camera_opening` |
| 66 | कैमरे की अनुमति नहीं मिली। ब्राउज़र की सेटिंग में अनुमति दें, या वीडियो फ़ाइल चुनें। | Camera permission was not given. Allow it in the browser settings, or upload a video file. | `camera_denied` |
| 67 | कैमरा नहीं खुला। दूसरा ऐप बंद करें, या वीडियो फ़ाइल चुनें। | The camera did not open. Close other apps that use it, or upload a video file. | `camera_failed` |
| 68 | रिकॉर्डिंग बीच में रुक गई। फिर से रिकॉर्ड करें। | The recording was interrupted. Record again. | `interrupted` |

## App: Count

From `web/strings.js`.

| # | Hindi | English | Key |
| --- | --- | --- | --- |
| 69 | वीडियो भेजा जा रहा है… | Sending the video… | `uploading` |
| 70 | साँसें गिनी जा रही हैं… | Counting breaths… | `counting` |
| 71 | आम तौर पर एक मिनट से कम लगता है। यह पेज खुला रखें। | This usually takes under a minute. Keep this page open. | `counting_sub` |
| 72 | थोड़ा ज़्यादा समय लग रहा है। कृपया रुकें। | This is taking longer than usual. Please wait. | `counting_slow` |
| 73 | वीडियो नहीं भेजा जा सका। इंटरनेट जाँचें और फिर से कोशिश करें। | The video could not be sent. Check the internet and try again. | `upload_failed` |
| 74 | नतीजा अभी नहीं मिला। फिर से कोशिश करें। | The result has not arrived. Try again. | `result_timeout` |
| 75 | सर्वर से जुड़ नहीं सके। इंटरनेट जाँचें और फिर से कोशिश करें। | Could not reach the server. Check the internet and try again. | `load_failed` |
| 76 | इस जाँच का नतीजा नहीं मिला। | No result was found for this check. | `not_ready` |

## App: Result

From `web/strings.js`.

| # | Hindi | English | Key |
| --- | --- | --- | --- |
| 77 | तेज़ साँस | Fast breathing | `fast` |
| 78 | तेज़ साँस — अभी कॉल करें | Fast breathing — call now | `fast_ghar` |
| 79 | तेज़ साँस — SAANS प्रोटोकॉल अपनाएँ | Fast breathing — follow SAANS protocol | `fast_asha` |
| 80 | तेज़ साँस नहीं मिली | Fast breathing was not detected | `not_fast` |
| 81 | सीमा के पास — फिर से गिनें | Close to the limit — count again | `borderline` |
| 82 | सीमा के पास | Close to the limit | `borderline_short` |
| 83 | नतीजा साफ़ नहीं — फिर से रिकॉर्ड करें | Inconclusive — retake | `inconclusive` |
| 84 | नतीजा साफ़ नहीं | Inconclusive | `inconclusive_short` |
| 85 | साँसें प्रति मिनट | breaths per minute | `bpm` |
| 86 | इस उम्र में तेज़ | Fast at this age | `cutoff_label` (removed) |
| 87 | {n} या ज़्यादा | {n} or more | `cutoff_value` (removed) |
| 88 | अभी अपनी आशा या डॉक्टर को कॉल करें, या बच्चे को आज ही स्वास्थ्य केंद्र ले जाएँ। | Call your ASHA worker or doctor now, or take the child to a health facility today. | `do_fast_ghar` |
| 89 | SAANS प्रोटोकॉल के अनुसार बच्चे की जाँच करें और रेफ़र करें। | Assess and refer the child as the SAANS protocol says. | `do_fast_asha` |
| 90 | इसका मतलब यह नहीं कि बच्चा ठीक है। चिंता हो तो स्वास्थ्य कार्यकर्ता को दिखाएँ। | This does not mean the child is well. If you are worried, see a health worker. | `do_not_fast` |
| 91 | एक साँस के फ़र्क से नतीजा बदल सकता है। अभी फिर से रिकॉर्ड करें। फिर भी सीमा के पास आए तो स्वास्थ्य कार्यकर्ता को दिखाएँ। | One breath more or less could change the answer. Record again now. If it is close again, see a health worker. | `do_borderline` |
| 92 | एक साँस के फ़र्क से नतीजा बदल सकता है। फिर से रिकॉर्ड करें, और पूरे एक मिनट साँसें खुद भी गिनें। | One breath more or less could change the answer. Record again, and also count by eye for one full minute. | `do_borderline_asha` |
| 93 | साँसों की गिनती नहीं हो सकी। | The breaths could not be counted. | `do_inconclusive` |
| 94 | ख़तरे के लक्षण | Danger signs | `danger_title` |
| 95 | इनमें से कुछ भी दिखे तो गिनती कुछ भी हो, तुरंत स्वास्थ्य केंद्र जाएँ: | If you see any of these, go to a health facility now, whatever the count: | `danger_lead` |
| 96 | पानी या दूध नहीं पी पा रहा | Cannot drink or breastfeed | `danger_drink` |
| 97 | बहुत सुस्त, जगाना मुश्किल | Very sleepy or hard to wake | `danger_sleepy` |
| 98 | दौरे पड़ना | Fits | `danger_fits` |
| 99 | साँस लेते समय छाती अंदर धँसना | Chest sucking in when breathing | `danger_chest` |
| 100 | 108 एम्बुलेंस को कॉल करें | Call 108 ambulance | `call_108` |
| 101 | हर साँस दिखाएँ | Show every breath | `show_breaths` |
| 102 | फिर से जाँचें | Check again | `check_again` |
| 103 | फिर से रिकॉर्ड करें | Record again | `retake` |
| 104 | जाँच की जानकारी | About this check | `details` |
| 105 | उम्र | Age | `d_age` |
| 106 | {n} महीने | {n} months | `d_age_value` |
| 107 | समय | Time | `d_time` |
| 108 | साफ़ वीडियो | Clear video used | `d_clean` |
| 109 | {n} सेकंड | {n} seconds | `d_clean_value` |
| 110 | गिनती | Counted by | `d_counted` |
| 111 | GINO (अपने आप) | GINO (automatic) | `d_auto` |
| 112 | आशा ने सुधारी (GINO: {n}) | Corrected by ASHA (GINO: {n}) | `d_manual` |

## App: Every breath

From `web/strings.js`.

| # | Hindi | English | Key |
| --- | --- | --- | --- |
| 113 | हर साँस | Every breath | `breaths_title` |
| 114 | हर निशान एक साँस है। हर पट्टी 10 सेकंड की है। | Each mark is one breath. Each strip is 10 seconds. | `breaths_lead` |
| 115 | लहर की चोटी पर टैप करके साँस जोड़ें। निशान पर टैप करके हटाएँ। | Tap a peak to add a breath. Tap a mark to remove it. | `edit_lead` |
| 116 | आपकी गिनती | Your count | `your_count` |
| 117 | {n} निशान | {n} marks | `mark_count` |
| 118 | साँस | Breath | `legend_breath` |
| 119 | आपने जोड़ी | Added by you | `legend_added` |
| 120 | हलचल, गिनती में नहीं | Movement, not counted | `legend_flagged` |
| 121 | पिछला बदलाव हटाएँ | Undo | `undo` |
| 122 | सुधारी गिनती सेव करें | Save corrected count | `save_count` |
| 123 | सेव हो रहा है… | Saving… | `saving` |
| 124 | सुधारी गिनती सेव हो गई | Corrected count saved | `correction_saved` |
| 125 | गिनती सेव नहीं हुई। आपके निशान इस पेज पर हैं। फिर से कोशिश करें। | The count was not saved. Your marks are still on this page. Try again. | `correction_failed` |
| 126 | यहाँ बच्चा हिल रहा था। यह हिस्सा गिनती में नहीं है। | The child was moving here. This part is not counted. | `flagged_tap` |
| 127 | वीडियो साफ़ नहीं था, इसलिए निशान बदलने पर भी नतीजा साफ़ नहीं रहेगा। | The video was not clear, so the result stays inconclusive even if you change the marks. | `still_inconclusive` |
| 128 | इस वीडियो से साँस की लहर नहीं बनी। | No breathing wave could be drawn from this video. | `no_wave` |
| 129 | नतीजे पर जाएँ | Back to result | `back_result` |
| 130 | साँस की लहर, {n} निशान | Breathing wave with {n} marks | `chart_label` |
| 131 | तीर वाले बटन से हिलें, Enter से निशान जोड़ें या हटाएँ | Arrow keys move, Enter adds or removes a mark | `chart_keys` |

## App: Family

From `web/strings.js`.

| # | Hindi | English | Key |
| --- | --- | --- | --- |
| 132 | परिवार स्क्रीन | Family screen | `family_title` |
| 133 | घर पर हुई जाँच का नतीजा यहाँ अपने आप आता है। | Results of checks at home appear here by themselves. | `family_lead` |
| 134 | आवाज़ वाला अलर्ट चालू करें | Turn on sound alert | `alerts_on` |
| 135 | अलर्ट चालू है। यह पेज खुला और फ़ोन की आवाज़ तेज़ रखें। | Alert is on. Keep this page open and the volume up. | `alerts_active` |
| 136 | इस फ़ोन पर अलर्ट पाएँ | Get alerts on this phone | `push_on` |
| 137 | तेज़ साँस गिनी गई तो सूचना आएगी, यह पेज बंद हो तब भी। एक फ़ोन पर एक ही परिवार के अलर्ट आते हैं। | You get a notification if fast breathing is counted, even when this page is closed. One phone gets alerts for one family. | `push_on_sub` |
| 138 | चालू हो रहा है… पहली बार में एक मिनट तक लग सकता है। | Turning on… The first time can take up to a minute. | `push_wait` |
| 139 | इस फ़ोन पर अलर्ट चालू हैं। सूचना के लिए इंटरनेट चाहिए, और वह देर से आ सकती है। | Alerts are on for this phone. They need the internet and can arrive late. | `push_active` |
| 140 | इस फ़ोन पर GINO की सूचनाएँ बंद हैं। ब्राउज़र की सेटिंग में इस साइट की सूचनाएँ चालू करें, फिर यह पेज दोबारा खोलें। | Notifications from GINO are blocked on this phone. Allow them for this site in the browser settings, then open this page again. | `push_denied` |
| 141 | अलर्ट चालू नहीं हुए। इंटरनेट जाँचें और फिर से कोशिश करें। | Alerts were not turned on. Check the internet and try again. | `push_failed` |
| 142 | इस ब्राउज़र में सूचनाएँ नहीं आ सकतीं। Android पर Chrome में खोलें, या सेटिंग में ईमेल लिखें। | This browser cannot show alerts. Use Chrome on Android, or add an email in settings. | `push_unsupported` |
| 143 | iPhone पर अलर्ट के लिए: Safari में यही पेज खुला रखें, शेयर बटन दबाएँ और “होम स्क्रीन में जोड़ें” चुनें। फिर होम स्क्रीन से GINO खोलें। iOS 16.4 या नया चाहिए। | For alerts on an iPhone: with this page open in Safari, tap Share, then “Add to Home Screen”. Then open GINO from the Home Screen. Needs iOS 16.4 or newer. | `push_iphone` |
| 144 | इस ऐप को परिवार का लिंक नहीं मिला। होम स्क्रीन से GINO हटाएँ, परिवार का लिंक Safari में खोलें और उसी पेज से फिर जोड़ें। | This app did not receive the family link. Remove GINO from the Home Screen, open the family link in Safari and add it again from that page. | `push_iphone_link` |
| 145 | अभी कोई जाँच नहीं | No checks yet | `family_empty` |
| 146 | घर पर जाँच होते ही नतीजा यहाँ दिखेगा। | The result will show here after a check at home. | `family_empty_sub` |
| 147 | सर्वर से संपर्क टूटा है। अभी अलर्ट नहीं आ सकते। | Not connected. Alerts cannot arrive right now. | `family_offline` |
| 148 | मैंने देख लिया | I have seen this | `seen` |
| 149 | दूसरे फ़ोन पर खोलें | Open on another phone | `share_title` |
| 150 | यह लिंक सिर्फ़ परिवार को भेजें। जिसके पास लिंक है, वह नतीजे देख सकता है। | Send this link only to family. Anyone with the link can see the results. | `share_lead` |
| 151 | लिंक भेजें | Share link | `share` |
| 152 | लिंक कॉपी हो गया | Link copied | `copied` |
| 153 | अलर्ट | Alert | `alert` |
| 154 | सबसे नया नतीजा | Latest result | `latest` |

## App: text outside the string list

From `web/index.html, web/app.js`.

| # | Hindi | English | Key |
| --- | --- | --- | --- |
| 155 | GINO को JavaScript चाहिए। | GINO needs JavaScript. | `noscript` |
| 156 | हि+En | (language button: both languages) | `names.both` |
| 157 | हिन्दी | (language button: Hindi) | `names.hi` |

## Reasons from the counter

From `core/analyze.py`. The app shows the reason when a result is INCONCLUSIVE. The others are saved with the result.

| # | Hindi | English | Key |
| --- | --- | --- | --- |
| 158 | साँस का संकेत साफ़ है। | Breathing signal is clear. | `ok` |
| 159 | तेज़ साँस नहीं मिली। इसका मतलब यह नहीं कि बच्चा ठीक है। चिंता हो तो स्वास्थ्य कार्यकर्ता को दिखाएँ। | Fast breathing was not detected. This does not mean the child is well. If you are worried, see a health worker. | `not_fast` |
| 160 | तेज़ साँस की सीमा के पास — फिर से गिनें | Close to the fast-breathing limit — count again | `borderline` |
| 161 | वीडियो बहुत अंधेरा है। बेहतर रोशनी में फिर से रिकॉर्ड करें। | The video is too dark. Record again in better light. | `too_dark` |
| 162 | कैमरा बहुत हिला। फ़ोन को स्थिर रखकर फिर से रिकॉर्ड करें। | The camera moved too much. Keep the phone still and record again. | `too_shaky` |
| 163 | स्थिर वीडियो काफ़ी नहीं है। बच्चा शांत हो तब फिर से रिकॉर्ड करें। | Not enough still video. Record again when the child is calm. | `too_little_clean` |
| 164 | साँस साफ़ नहीं दिखी। छाती और पेट दिखाते हुए फिर से रिकॉर्ड करें। | Breathing could not be seen clearly. Show the chest and belly and record again. | `weak_signal` |
| 165 | गिनती आपस में मेल नहीं खाई। फिर से रिकॉर्ड करें। | The counts did not agree. Record again. | `methods_disagree` |
| 166 | वीडियो पढ़ा नहीं जा सका। फिर से रिकॉर्ड करें। | The video could not be read. Record again. | `unreadable_video (infra/analyze/analyze_handler.py)` |

## Push alert

From `infra/analyze/push.py`. Both languages are always sent together.

| # | Hindi | English | Key |
| --- | --- | --- | --- |
| 167 | GINO: तेज़ साँस | GINO: Fast breathing | `title` |
| 168 | GINO: तेज़ साँस गिनी गई — कृपया आज ही स्वास्थ्य कार्यकर्ता से बच्चे की जाँच करवाएँ | GINO: fast breathing counted — please have a health worker check the child today | `body` |

## Alert email

From `infra/analyze/analyze_handler.py`. `{…}` is filled in by the app. The subject is in English only: "GINO alert: FAST breathing".

| # | Hindi | English | Key |
| --- | --- | --- | --- |
| 169 | GINO: तेज़ साँस | GINO: FAST breathing | `heading` |
| 170 | {age} महीने के बच्चे की साँस की गिनती {bpm} प्रति मिनट आई, जो इस उम्र के लिए तेज़ है। | A child aged {age} months was counted at {bpm} breaths per minute, which is fast for this age. | `count` |
| 171 | गाँव: {village} | Village: {village} | `village` |
| 172 | यह बीमारी की पहचान नहीं है। कृपया आज ही स्वास्थ्य कार्यकर्ता से बच्चे की जाँच करवाएँ। | This is not a diagnosis. Please have a health worker check the child today. | `advice` |

## Messages from the server

From `infra/api/api_handler.py`. Mostly for rare errors. The app checks most of these itself first.

| # | Hindi | English | Key |
| --- | --- | --- | --- |
| 173 | अनुरोध सही JSON नहीं है। | The request is not valid JSON. | `bad_json` |
| 174 | उम्र 0 से 59 महीने के बीच पूरी संख्या होनी चाहिए। | Age must be a whole number from 0 to 59 months. | `bad_age` |
| 175 | मोड ghar या asha होना चाहिए। | Mode must be ghar or asha. | `bad_mode` |
| 176 | गाँव का नाम लिखें, अधिकतम 100 अक्षर। | Enter a village name of up to 100 letters. | `bad_village` |
| 177 | यह जाँच ID सही नहीं है। | This check ID is not valid. | `bad_id` |
| 178 | सही ईमेल पता लिखें। | Enter a valid email address. | `bad_email` |
| 179 | परिवार कोड नहीं है या सही नहीं है। | The family code is missing or not valid. | `bad_family` |
| 180 | इस ईमेल पर पहले से किसी दूसरे परिवार के अलर्ट जाते हैं। दूसरा ईमेल लिखें, या पहले GINO अलर्ट ईमेल में दिए लिंक से उसे बंद करें। | This email already gets alerts for another family. Use another email, or first unsubscribe with the link in a GINO alert email. | `email_in_use` |
| 181 | इस फ़ोन का अलर्ट पंजीकरण सही नहीं है। | This phone's alert subscription is not valid. | `bad_push` |
| 182 | सुधारी गई साँसें सही नहीं हैं। | The corrected breaths are not valid. | `bad_breaths` |
| 183 | नहीं मिला। | Not found. | `not_found` |
| 184 | कुछ गड़बड़ हुई। फिर से कोशिश करें। | Something went wrong. Try again. | `server` |
| 185 | अलर्ट पाने के लिए AWS से आया ईमेल खोलें और पुष्टि करें। | Open the email from AWS and confirm to receive alerts. | `subscribe` |

## App: Village lists (added 20 December, new texts to check)

From `web/strings.js`. Also used in the CSV file.

| # | Hindi | English | Key |
| --- | --- | --- | --- |
| 186 | गाँवों की सूचियाँ | Village lists | `village_title` |
| 187 | सूची देखें और Excel के लिए डाउनलोड करें | See the list and download it for Excel | `village_link_sub` |
| 188 | नाम ऑनलाइन सेव नहीं किए जाते। गाँव का नाम जानने वाला कोई भी यह सूची देख सकता है; साइन-इन अगला कदम है। | No names are stored online. Anyone who knows the village name can see this list; sign-in comes next. | `village_note` |
| 189 | (removed) | (removed) | `village_missing` |
| 190 | इस गाँव की कोई जाँच नहीं मिली | No checks found for this village | `village_empty` |
| 191 | गाँव का नाम हर बार एक जैसा लिखा होना चाहिए। | The village name must be spelled the same way each time. | `village_empty_sub` |
| 192 | {n} जाँचें, सबसे नई पहले | {n} checks, newest first | `village_count` |
| 193 | हर गाँव की सिर्फ़ सबसे नई {n} जाँचें मिलती हैं। | Only the newest {n} checks of each village are included. | `village_limit` |
| 194 | (removed) | (removed) | `village_looking` |
| 195 | कुछ जाँचों में पता नहीं चला कि गिनती सुधारी गई थी या नहीं। फ़ाइल में वहाँ “पता नहीं” लिखा होगा। | For some checks we could not find out whether the count was corrected. The file says “Unknown” there. | `village_unsure` |
| 196 | आशा ने सुधारी | Corrected by ASHA | `corrected_by_asha` |
| 197 | (removed) | (removed) | `download_csv` |
| 198 | सूची डाउनलोड हो रही है | The list is downloading | `downloaded` |
| 199 | तारीख और समय | Date and time | `csv_time` |
| 200 | हाँ | Yes | `yes` |
| 201 | नहीं | No | `no` |
| 202 | पता नहीं | Unknown | `unknown` |

## App: helper, get help, names and header (added 20 December, new texts to check)

From `web/strings.js`. **Check the safety texts first:** `h_go`, `h_none`, `h_other`, `h_count_odd`, `h_count_conflict` and `danger_temperature`.

| # | Hindi | English | Key |
| --- | --- | --- | --- |
| 203 | घर की जाँच | Home check | `band_ghar` |
| 204 | आशा विज़िट | ASHA visit | `band_asha` |
| 205 | मेरी आशा का फ़ोन नंबर | My ASHA's phone number | `ashaPhone` |
| 206 | ज़रूरी नहीं। सिर्फ़ इसी फ़ोन पर रहता है। | Optional. Stays on this phone only. | `ashaPhone_hint` |
| 207 | सही फ़ोन नंबर लिखें, जैसे 98765 43210 | Enter a valid phone number, like 98765 43210 | `bad_phone` |
| 208 | बच्चे का नाम या उपनाम | Child's name or nickname | `child_name` |
| 209 | ज़रूरी नहीं। नाम सिर्फ़ इसी फ़ोन पर रहते हैं। | Optional. Names stay on this phone only. | `child_name_hint` |
| 210 | मदद लें | Get help | `get_help` |
| 211 | 108, आपकी आशा, नज़दीकी स्वास्थ्य केंद्र | 108, your ASHA, nearest health centre | `get_help_sub` |
| 212 | ख़तरे का लक्षण दिखे तो रुकें नहीं। अभी 108 को कॉल करें। | If you see a danger sign, do not wait. Call 108 now. | `get_help_lead` |
| 213 | मेरी आशा को कॉल करें | Call my ASHA | `call_asha` |
| 214 | कॉल बटन के लिए सेटिंग में अपनी आशा का नंबर जोड़ें | Add your ASHA's number in Settings to get a call button | `add_asha_phone` |
| 215 | नज़दीकी स्वास्थ्य केंद्र खोजें | Find nearest health centre | `find_centre` |
| 216 | बच्चों का डॉक्टर खोजें | Find a child doctor | `find_doctor` |
| 217 | Google Maps खुलेगा और आपकी लोकेशन माँग सकता है। GINO आपकी लोकेशन न देखता है, न भेजता है। | This opens Google Maps, which may ask for your location. GINO does not see or send your location. | `maps_note` |
| 218 | मदद चाहिए? | Need help? | `need_help` |
| 219 | सुझाव, साथ में गिनती, ख़तरे के लक्षण | Tips, counting together, danger signs | `need_help_sub` |
| 220 | GINO सहायक | GINO Helper | `helper_title` |
| 221 | GINO सहायक सिर्फ़ तय सुरक्षा सलाह देता है। यह बीमारी की पहचान नहीं करता। | GINO Helper gives fixed safety guidance. It does not diagnose. | `helper_footer` |
| 222 | पढ़कर सुनाएँ | Read aloud | `voice_on` |
| 223 | आवाज़ बंद करें | Stop reading | `voice_off` |
| 224 | इस फ़ोन में इस भाषा की आवाज़ नहीं है। | This phone has no voice for this language. | `voice_missing` |
| 225 | किस चीज़ में मदद चाहिए? | What do you need help with? | `h_hello` |
| 226 | इस बार गिनती साफ़ नहीं हुई। अगली बार के लिए: | The count was not clear this time. For the next one: | `h_hello_unclear` |
| 227 | ख़तरे के लक्षण जाँचें | Check danger signs | `h_opt_danger` |
| 228 | बच्चा रो रहा है या हिल रहा है | The child is crying or moving | `h_opt_crying` |
| 229 | रिकॉर्ड करने के सुझाव | Tips for recording | `h_opt_tips` |
| 230 | साथ में गिनें | Count together | `h_opt_count` |
| 231 | कुछ और | Something else | `h_opt_other` |
| 232 | दूसरी मदद | Other help | `h_opt_menu` |
| 233 | इस पर यहाँ सलाह नहीं मिल सकती। अपनी आशा या डॉक्टर से पूछें। | I can't advise on that. Ask your ASHA or doctor. | `h_other` |
| 234 | रोने से साँस तेज़ हो जाती है, इसलिए पहले बच्चे को शांत करें। उसे गोद में लें या दूध पिलाएँ। | Crying makes breathing faster, so calm the child first. Hold the child close or breastfeed. | `h_calm` |
| 235 | क्या बच्चा अब शांत है? | Is the child calm now? | `h_calm_ask` |
| 236 | हाँ, शांत है | Yes, calm | `h_calm_yes` |
| 237 | अभी नहीं | Not yet | `h_calm_no` |
| 238 | कुछ मिनट रुकें, फिर देखें। बच्चा शांत न हो या आपको चिंता हो, तो स्वास्थ्य कार्यकर्ता को दिखाएँ। | Wait a few minutes, then look again. If the child does not settle, or you are worried, see a health worker. | `h_calm_wait` |
| 239 | अब फिर से रिकॉर्ड करें। | Now record again. | `h_ready` |
| 240 | फ़ोन को किसी चीज़ से टिकाएँ। छाती और पेट बॉक्स में रखें। रोशनी अच्छी हो और बच्चा शांत हो। | Rest the phone on something. Keep the chest and belly in the box. Use good light, and wait until the child is calm. | `h_tip_general` |
| 241 | खिड़की के पास जाएँ या बत्ती जलाएँ। रोशनी बच्चे की छाती और पेट पर पड़े। | Move near a window or turn on a light. The light should fall on the child's chest and belly. | `h_tip_too_dark` |
| 242 | फ़ोन हाथ में न पकड़ें। उसे स्टैंड पर रखें या किताबों से टिकाएँ, और 60 सेकंड तक न छुएँ। | Do not hold the phone. Put it on a stand or lean it on some books, and do not touch it for 60 seconds. | `h_tip_too_shaky` |
| 243 | तब रिकॉर्ड करें जब बच्चा शांत हो या सो रहा हो। पूरे 60 सेकंड रिकॉर्ड करें। | Record when the child is calm or asleep. Record for the full 60 seconds. | `h_tip_too_little_clean` |
| 244 | बॉक्स को छाती और पेट से भर दें। मोटे कपड़े या कंबल हटाएँ, पर बच्चे को ठंड न लगने दें। | Fill the box with the chest and belly. Move thick clothes or blankets aside, but do not let the child get cold. | `h_tip_weak_signal` |
| 245 | बॉक्स में सिर्फ़ बच्चे की छाती और पेट हों। हाथ और दूसरे लोग बॉक्स से बाहर रहें। फ़ोन को किसी चीज़ से टिकाएँ। | Only the child's chest and belly should be in the box. Keep hands and other people out of it. Rest the phone on something. | `h_tip_methods_disagree` |
| 246 | फ़ाइल चुनने के बजाय ऐप के कैमरे से नया वीडियो बनाएँ। | Make a new video with the app's camera instead of choosing a file. | `h_tip_unreadable_video` |
| 247 | क्या बच्चे में यह लक्षण है? | Does the child have this sign? | `h_sign_ask` |
| 248 | 2 महीने से छोटा है, और छूने पर गर्म या ठंडा लगता है | Under 2 months, and feels hot or cold | `danger_temperature` |
| 249 | पक्का नहीं पता | Not sure | `not_sure` |
| 250 | अभी जाएँ | Go now | `h_go_title` |
| 251 | यह ख़तरे का लक्षण है। गिनती कुछ भी हो, तुरंत स्वास्थ्य केंद्र जाएँ। | This is a danger sign. Go to a health facility now, whatever the count. | `h_go` |
| 252 | आपने कोई लक्षण नहीं चुना। इसका मतलब यह नहीं कि बच्चा ठीक है। चिंता हो तो अपनी आशा या डॉक्टर को दिखाएँ। | You did not mark any sign. This does not mean the child is well. If you are worried, see your ASHA or doctor. | `h_none` |
| 253 | बच्चा शांत हो। छाती या पेट को देखें और हर बार ऊपर उठने पर बड़ा बटन दबाएँ। पूरे 60 सेकंड गिनें। | The child should be calm. Watch the chest or belly and tap the big button each time it rises. Count for the full 60 seconds. | `h_count_how` |
| 254 | गिनती शुरू करें | Start counting | `h_count_start` |
| 255 | हर साँस पर दबाएँ | Tap for each breath | `h_tap` |
| 256 | रोकें | Stop | `h_count_stop` |
| 257 | फिर से गिनें | Count again | `h_count_again` |
| 258 | गिनती बीच में रुक गई, इसलिए कोई नतीजा नहीं है। फिर से गिनें। | The count was interrupted, so there is no result. Count again. | `h_count_broken` |
| 259 | {n} की गिनती पर भरोसा नहीं किया जा सकता। फिर से गिनें। अगर बच्चा बहुत धीरे या रुक-रुककर साँस ले रहा है, तो अभी 108 को कॉल करें। | A count of {n} cannot be relied on. Count again. If the child is breathing very slowly or with pauses, call 108 now. | `h_count_odd` |
| 260 | GINO ने तेज़ साँस गिनी थी। सिर्फ़ इस गिनती पर भरोसा न करें। बच्चे को आज ही स्वास्थ्य कार्यकर्ता को दिखाएँ। | GINO counted fast breathing. Do not rely on this count alone. Have a health worker see the child today. | `h_count_conflict` |
| 261 | यह गिनती सेव नहीं होती। | This count is not saved. | `h_count_unsaved` |
| 262 | आपने गिना | Counted by you | `counted_by_you` |
| 263 | नाम सिर्फ़ इसी फ़ोन पर रहते हैं। | Names stay on this phone only. | `names_local` |
| 264 | फ़ाइल में ये नाम होंगे। उसे सोच-समझकर ही भेजें। | The file includes these names. Share it with care. | `csv_names` |

## App: village on each visit, and lists of all villages (added 20 December, new texts to check)

From `web/strings.js`.

| # | Hindi | English | Key |
| --- | --- | --- | --- |
| 265 | जाँच इसी गाँव की सूची में सेव होगी। | The check is saved in this village's list. | `visit_village_hint` |
| 266 | पहले इस्तेमाल किए गाँव | Villages used before | `villages_used` |
| 267 | नया गाँव | New village | `new_village` |
| 268 | गाँव का नाम लिखें | Enter the village name | `bad_village` |
| 269 | गाँव चुनें | Choose a village | `village_choose` |
| 270 | अभी कोई गाँव नहीं | No villages yet | `village_none` |
| 271 | पहली आशा विज़िट के बाद गाँव यहाँ दिखेगा। | A village shows here after your first ASHA visit. | `village_none_sub` |
| 272 | आशा विज़िट शुरू करें | Start an ASHA visit | `start_visit` |
| 273 | सभी गाँवों की सूचियाँ लाई जा रही हैं… | Getting the lists of all villages… | `village_getting_all` |
| 274 | सभी गाँवों की सूचियाँ नहीं मिलीं, इसलिए फ़ाइल नहीं बनी। इंटरनेट जाँचें और फिर से कोशिश करें। | Not every village list could be loaded, so no file was made. Check the internet and try again. | `village_all_failed` |
| 275 | किसी गाँव की कोई जाँच नहीं मिली | No checks found for any village | `village_empty_all` |
| 276 | इस गाँव की सूची डाउनलोड करें (CSV) | Download this village (CSV) | `download_village` |
| 277 | सभी गाँवों की सूची डाउनलोड करें (CSV) | Download all villages (CSV) | `download_all` |
| 278 | इस फ़ोन से हटाएँ | Remove from this phone | `village_remove` |
| 279 | इस फ़ोन से हटाएँ? | Remove from this phone? | `village_remove_ask` |
| 280 | “{name}” सिर्फ़ इस फ़ोन के सुझावों से हटेगा। इस गाँव की कोई जाँच नहीं मिटेगी। | “{name}” is only removed from the suggestions on this phone. No checks are deleted. | `village_remove_text` |
| 281 | हटाएँ | Remove | `remove` |
| 282 | रहने दें | Cancel | `cancel` |

## App: age limit and "Breathing rate for age" chart (added 20 December, new texts to check)

From `web/strings.js`. Nos. 283–285 are shown under the number. No. 295 is read aloud by screen readers and is not visible.

| # | Hindi | English | Key |
| --- | --- | --- | --- |
| 283 | 2 महीने से कम उम्र में तेज़: {n} या ज़्यादा (WHO) | Fast for age under 2 months: {n} or more (WHO) | `age_limit_0` |
| 284 | 2–11 महीने की उम्र में तेज़: {n} या ज़्यादा (WHO) | Fast for age 2–11 months: {n} or more (WHO) | `age_limit_2` |
| 285 | 1–5 साल की उम्र में तेज़: {n} या ज़्यादा (WHO) | Fast for age 1–5 years: {n} or more (WHO) | `age_limit_12` |
| 286 | उम्र के हिसाब से साँस की गति | Breathing rate for age | `age_chart` |
| 287 | उम्र, महीनों में | Age in months | `age_axis` |
| 288 | इस उम्र में तेज़ | Fast for age | `zone_fast` |
| 289 | सीमा के पास | Close to the limit | `zone_borderline` |
| 290 | तेज़ नहीं | Not fast | `zone_not_fast` |
| 291 | यह बच्चा | This child | `zone_child` |
| 292 | इस उम्र की सीमा से ऊपर। कृपया बच्चे को आज ही स्वास्थ्य कार्यकर्ता को दिखाएँ। | Above the limit for this age. Please show the child to a health worker today. | `caption_fast` |
| 293 | सीमा के पास। कृपया फिर से गिनें। | Close to the limit. Please count again. | `caption_borderline` |
| 294 | इस उम्र की तेज़ साँस की सीमा से नीचे। | Below the fast-breathing limit for this age. | `caption_not_fast` |
| 295 | चार्ट। बिंदु यह बच्चा है: उम्र {age} महीने, {n} साँसें प्रति मिनट। हिस्सा: {zone}। इस उम्र में {cutoff} या ज़्यादा तेज़ है। | Chart. The dot is this child: age {age} months, {n} breaths per minute. Zone: {zone}. At this age, {cutoff} or more is fast. | `age_chart_label` |
| 296 | इस उम्र की सीमा से ऊपर। SAANS प्रोटोकॉल अपनाएँ और बच्चे को रेफ़र करें। | Above the limit for this age. Follow the SAANS protocol and refer the child. | `caption_fast_asha` |

## App: village report, PDF (added 20 December, new texts to check)

From `web/strings.js`.

| # | Hindi | English | Key |
| --- | --- | --- | --- |
| 297 | इस गाँव की रिपोर्ट डाउनलोड करें (PDF) | Download report (PDF): this village | `report_village` |
| 298 | सभी गाँवों की रिपोर्ट डाउनलोड करें (PDF) | Download report (PDF): all villages | `report_all` |
| 299 | GINO — आशा विज़िट | GINO — ASHA visits | `report_title` |
| 300 | आशा: {name} | ASHA: {name} | `report_asha` |
| 301 | जाँचें: {from} से {to} तक | Checks from {from} to {to} | `report_dates` |
| 302 | रिपोर्ट बनी: {time} | Report made: {time} | `report_made` |
| 303 | प्रिंट करें या PDF सेव करें | Print or save as PDF | `report_print` |
| 304 | अगली स्क्रीन पर “PDF के रूप में सेव करें” चुनें। | On the next screen, choose “Save as PDF”. | `report_hint` |
| 305 | GINO साँसें गिनता है; यह बीमारी की पहचान नहीं करता। नाम सिर्फ़ इसी फ़ोन पर सेव रहते हैं। | GINO counts breaths; it does not diagnose. Names are stored only on this phone. | `report_footer` |
| 306 | पता नहीं कि गिनती सुधारी गई थी या नहीं | Not known if the count was corrected | `report_unsure` |
| 307 | महीने | months | `report_months` |
