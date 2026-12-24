"""Every word on the screens, in English and Hindi. Change wording here only."""
import re

T = {
 "tag": ("Find double UPI payments before the customer has to ask.", "ग्राहक के पूछने से पहले डबल UPI पेमेंट पकड़ें।"),
 "gap": ("{m} min", "{m} मिनट"),
 "one": ("1 payment to check", "1 पेमेंट जाँचना है"),
 "next1": ("Step 1: enter an amount and tap Save above.", "कदम 1: ऊपर रकम लिखें और सेव दबाएँ।"),
 "next2": ("Step 2: choose what happens after the counter.", "कदम 2: अब चुनें कि आगे क्या हुआ।"),
 "next3": ("Step 3: open To check and see what the shopkeeper sees.", "कदम 3: जाँच करें खोलें और देखें दुकानदार को क्या दिखता है।"),
 "sim": ("Practice demo with simulated data. Not connected to UPI or any bank.", "यह अभ्यास डेमो है। डेटा नकली है। UPI या बैंक से जुड़ा नहीं है।"),
 "counter": ("Counter", "काउंटर"), "check": ("To check", "जाँच करें"), "search": ("Search", "खोजें"),
 "alert": ("{n} payments to check", "{n} पेमेंट जाँचने हैं"), "open": ("See now", "अभी देखें"),
 "c_title": ("Payment not visible?", "पेमेंट नहीं दिख रहा?"),
 "c_help": ("Enter the amount and save. Then continue serving.", "रकम लिखें और सेव करें। फिर काम जारी रखें।"),
 "amount": ("Amount (₹)", "रकम (₹)"), "save": ("Save", "सेव करें"),
 "saved": ("Saved: ₹{a} at {t}", "सेव हो गया: ₹{a}, समय {t}"),
 "ask": ("What does the customer's phone show?", "ग्राहक के फ़ोन पर क्या दिख रहा है?"),
 "processing": ("Processing", "प्रोसेसिंग"), "failed": ("Failed", "फ़ेल"), "success": ("Successful", "सफल"),
 "g_processing": ("**Don't assume it failed.** Check your payment history for this amount first. If you still can't see it, you can take cash or another payment. This entry helps spot a double payment later.",
                  "**इसे फ़ेल न मानें।** पहले अपनी पेमेंट लिस्ट में यह रकम देखें। फिर भी न दिखे तो नकद या दूसरा पेमेंट ले सकते हैं। यह एंट्री बाद में डबल पेमेंट पहचानने में मदद करेगी।"),
 "g_failed": ("**You can take another payment.** Keep this entry, in case the first payment arrives later.",
              "**आप दूसरा पेमेंट ले सकते हैं।** यह एंट्री रहने दें, शायद पहला पेमेंट बाद में आ जाए।"),
 "g_success": ("**Don't rely on the customer's screen alone.** Check your payment history. If it isn't there, note the UPI reference number from the customer's phone.",
               "**सिर्फ़ ग्राहक की स्क्रीन पर भरोसा न करें।** अपनी पेमेंट लिस्ट देखें। वहाँ न हो तो ग्राहक के फ़ोन से UPI रेफ़रेंस नंबर लिख लें।"),
 "cash": ("Cash taken", "नकद ले लिया"), "cash_ok": ("Cash noted. If the UPI payment also arrives, it will appear in To check.", "नकद लिख लिया। UPI पेमेंट भी आ गया तो जाँच सूची में दिखेगा।"),
 "undo_log": ("Remove this entry", "यह एंट्री हटाएँ"),
 "k_title": ("To check today", "आज जाँचें"), "none": ("Nothing to check right now.", "अभी कुछ जाँचना नहीं है।"),
 "possible": ("Possible double payment", "शायद डबल पेमेंट"), "possible_cash": ("Cash taken, and a UPI payment came too", "नकद लिया, और UPI पेमेंट भी आया"),
 "first": ("Payment 1", "पेमेंट 1"), "second": ("Payment 2", "पेमेंट 2"), "cash_at": ("Cash noted", "नकद लिखा"), "upi_at": ("UPI came", "UPI आया"),
 "why": ("Why it is shown", "क्यों दिखाया"), "why_cash": ("Same amount as the cash entry, around the same time", "नकद एंट्री जितनी ही रकम, लगभग उसी समय"),
 "same": ("Same purchase", "एक ही खरीदारी"), "separate": ("Separate purchases", "अलग खरीदारी"), "unsure": ("Not sure", "पक्का नहीं"),
 "todo_return": ("Extra money to return", "लौटाने वाले पैसे"), "return_help": ("Return ₹{a} from your payment app or in cash. This app cannot send money.", "₹{a} अपने पेमेंट ऐप से या नकद लौटाएँ। यह ऐप पैसे नहीं भेज सकता।"),
 "returned": ("Money returned", "पैसे लौटा दिए"), "undo": ("Undo", "वापस लें"), "done": ("Done today", "आज पूरे हुए"),
 "s_title": ("Customer says \"I paid twice\"?", "ग्राहक कहता है \"दो बार पैसे कटे\"?"), "day": ("Day", "दिन"),
 "found": ("₹{a}: {n} successful", "₹{a} के {n} सफल पेमेंट"), "nothing": ("No payment of ₹{a} on this day. Try the day before or after.", "इस दिन ₹{a} का कोई पेमेंट नहीं। एक दिन पहले या बाद का देखें।"),
 "s_note": ("The same amount does not prove a double payment. Match the time and the last digits of the reference with the customer's bank statement.", "रकम एक जैसी होना डबल पेमेंट का सबूत नहीं है। समय और रेफ़रेंस के आख़िरी अंक ग्राहक के बैंक स्टेटमेंट से मिलाएँ।"),
 "col_time": ("Time", "समय"), "col_status": ("Status", "स्थिति"), "col_ref": ("Reference ends", "रेफ़रेंस के अंत में"), "logged": ("Problem noted at the counter: {t}", "काउंटर पर समस्या लिखी गई: {t}"),
 "demo": ("Demo controls (not part of the product)", "डेमो कंट्रोल (प्रोडक्ट का हिस्सा नहीं)"),
 "demo_help": ("First save a payment on screen 1. Then pretend what happens next.", "पहले स्क्रीन 1 पर पेमेंट सेव करें। फिर आगे क्या हुआ, यह चुनें।"),
 "d_again": ("Customer pays ₹{a} again", "ग्राहक ₹{a} फिर से देता है"), "d_late": ("The first ₹{a} arrives late", "पहला ₹{a} देर से आता है"),
 "d_common": ("₹{a} is a common amount in this shop, so the app does not alert: it could be two different customers. Search can still find it. Try ₹1250 to see an alert.", "₹{a} इस दुकान में आम रकम है, इसलिए अलर्ट नहीं आया: ये दो अलग ग्राहक हो सकते हैं। खोज में मिल जाएगा। अलर्ट देखने के लिए ₹1250 आज़माएँ।"),
 "reset": ("Reset demo", "डेमो फिर से शुरू करें"), "clock": ("Demo time", "डेमो समय"),
}
REASONS = {
 "Two payments for the same bill": "एक ही बिल के दो पेमेंट",
 "You logged a payment problem for this amount": "आपने इस रकम की समस्या लिखी थी",
 "Same person paid both": "दोनों एक ही व्यक्ति ने दिए",
 "Payer not shown for one or both": "पेमेंट करने वाले का नाम नहीं दिखता",
 "Paid from two different accounts": "दो अलग खातों से आए",
 "Less than a minute apart": "एक मिनट से कम का अंतर",
 "Uncommon amount in this shop": "इस दुकान में यह रकम कम आती है",
 "Common amount in this shop": "इस दुकान में यह रकम आम है",
}

def text(key, hindi=False, **k):
    return T[key][1 if hindi else 0].format(**k)

def reasons(line, hindi=False):
    parts = line.split("; ")
    if not hindi:
        return parts
    return [re.sub(r"^(\d+) min apart$", r"\1 मिनट का अंतर", REASONS.get(p, p)) for p in parts]
