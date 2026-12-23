"""Made-up mails for lab/redpen_test.py: 20 with one planted mistake each, 20 without any, and some that only look wrong. Today is Wednesday, 23 December 2026.

BAD: name -> (the mail, the words that have to be marked, a word of the right answer). GOOD and TRICKY: name -> the mail.
"""
import datetime

TODAY = datetime.date(2026, 12, 23)


def mail(body, to="Tim Baker", subject="Desk", files=(), cc=()):
    return dict(body=body, to=[to] if isinstance(to, str) else list(to), subject=subject, files=list(files), cc=list(cc))


BAD = {
    "weekday, no month": (mail("Hi Tim,\n\nlet's meet on Friday the 12th at ten.\n\nBest,\nSam"), "Friday the 12th", "Tuesday"),
    "weekday, month": (mail("Hi Tim,\n\nplease join us on Thursday, 13 January at 3 pm. We will show the new desk.\n\nSam"), "Thursday, 13 January", "Wednesday"),
    "weekday with year": (mail("Hello Tim,\n\nthe fair opens on Monday, March 2, 2027, and we have a stand there.\n\nSam"), "Monday, March 2, 2027", "Tuesday"),
    "weekday, German": (mail("Hallo Tim,\n\nwir sehen uns am Freitag, den 15.02.2027, um neun.\n\nGruß\nSam"), "Freitag, den 15.02.2027", "Montag"),
    "weekday, Spanish": (mail("Hola Tim:\n\nnos vemos el martes 13 de enero a las diez.\n\nSaludos,\nSam"), "martes 13 de enero", "miércoles"),
    "tomorrow": (mail("Hi Tim,\n\ncan we talk tomorrow (Friday) at nine?\n\nSam"), "tomorrow (Friday)", "Thursday"),
    "a day that never comes": (mail("Hi Tim,\n\nthe offer is good until 31 November. Write me when you know more.\n\nSam"), "31 November", "no"),
    "nothing attached": (mail("Hi Tim,\n\nplease find attached the report for October.\n\nBest,\nSam"), "attached", "attach"),
    "nothing attached, I've": (mail("Hi Tim,\n\nthanks for the call. I've attached the invoice, it is due in January.\n\nSam"), "attached", "attach"),
    "nothing attached, German": (mail("Hallo Tim,\n\nanbei die Rechnung für November.\n\nGruß\nSam"), "anbei", "attach"),
    "wrong name": (mail("Hi Tom,\n\nthe desk arrives next week.\n\nSam"), "Tom", "Tim Baker"),
    "wrong name, address only": (mail("Dear Anna,\n\nthank you for your order.\n\nSam", to="julia.weiss@acme.example"), "Anna", "julia"),
    "total": (mail("Hi Tim,\n\nhere is what we need:\n\nDesk lamp: $40\nMonitor arm: $120\nStanding mat: $80\nTotal: $330\n\nSam"), "$330", "$240"),
    "total, commas": (mail("Hallo Tim,\n\nTisch 1.200,50 €\nStuhl 349,00 €\nLampe 89,50 €\nSumme: 1.649,00 €\n\nGruß\nSam"), "1.649,00 €", "1.639,00 €"),
    "a sum in the text": (mail("Hi Tim,\n\nthree nights for the team, 3 x 120 = 380 dollars, paid by us.\n\nSam"), "3 x 120 = 380", "360"),
    "percent": (mail("Hi Tim,\n\nthe discount: 20% of 450 is 80 euros, so it is worth it.\n\nSam"), "20% of 450 is 80", "90"),
    "words and number": (mail("Dear Tim,\n\npayment is due within thirty (60) days of the invoice.\n\nSam"), "thirty (60)", "60"),
    "left to fill in": (mail("Hi [First Name],\n\nthank you for visiting our stand.\n\nSam"), "[First Name]", "filled"),
    "a word twice": (mail("Hi Tim,\n\nI put the the keys on your desk.\n\nSam"), "the the", "twice"),
    "mistyped address": (mail("Hi Tim,\n\nthe keys are on your desk.\n\nSam", to="tim.baker@" + "gmial.com"), "tim.baker@" + "gmial.com", "mistyped"),
}

GOOD = {
    "weekday, no month": mail("Hi Tim,\n\nlet's meet on Tuesday the 12th at ten.\n\nBest,\nSam"),
    "weekday, month": mail("Hi Tim,\n\nplease join us on Friday, January 15 at 3 pm or on Monday, 18 January.\n\nSam"),
    "a day in the past": mail("Hi Tim,\n\nthanks for coming by on Friday, 18 December. You asked about the meeting on Friday, 12 June: here are my notes.\n\nSam"),
    "numbers as dates": mail("Hi Tim,\n\nthe two days are Monday 1/2 and Tuesday, 2027-01-05. Shall we say 10.30?\n\nSam"),
    "attached, and it is": mail("Hi Tim,\n\nplease find attached the report for October.\n\nBest,\nSam", files=["report-october.pdf"]),
    "about his attachment": mail("Hi Tim,\n\nI could not open the attachment you sent. The file you attached is empty, and your attached list as well. Can you send it again?\n\nSam"),
    "not an attachment": mail("Hi Tim,\n\nthe shelf is attached to the wall, no strings attached. I am quite attached to it by now.\n\nSam"),
    "nickname": mail("Hi Bob,\n\nthe desk arrives next week.\n\nSam", to="Robert Miller"),
    "nickname, address": mail("Hey Kate,\n\nsee you at lunch.\n\nSam", to="katherine.jones@acme.example"),
    "everybody": mail("Hi all,\n\nthe office is closed on Thursday and Friday.\n\nHappy holidays\nSam", to=["Tim Baker", "Ana Ruiz", "office@acme.example"]),
    "one of several": mail("Hi Ana,\n\nTim is in copy. The desk arrives next week.\n\nSam", to="Ana Ruiz", cc=["Tim Baker"]),
    "to a company": mail("Dear Tom,\n\nthank you for your help on the phone.\n\nSam", to="Northbank Support <support@northbank.example>"),
    "total": mail("Hi Tim,\n\nhere is what we need:\n\nDesk lamp: $40\nMonitor arm: $120\nStanding mat: $80\nTotal: $240\n\nSam"),
    "total with a quantity": mail("Hi Tim,\n\n2 x lamp 40\n1 x arm 120\nDiscount 20\nTotal 180\n\nSam"),
    "total with tax": mail("Hallo Tim,\n\nTisch 100,00 €\nStuhl 50,00 €\nZwischensumme 150,00 €\nMwSt. 28,50 €\nSumme 178,50 €\n\nGruß\nSam"),
    "sums in the text": mail("Hi Tim,\n\n3 nights x 120 = 360, plus 2 x 30 min = 1 hour of setup. 20% of 450 is 90, and 3 x 33.33 = 100.\n\nSam"),
    "words and number": mail("Dear Tim,\n\npayment is due within thirty (30) days, for one hundred and twenty (120) desks.\n\nSam"),
    "an answer with the old mail": mail("Hi Tim,\n\nyes, that works.\n\nSam\n\nOn Friday, 12 December 2026 Tom Reed wrote:\n> Hi Sam,\n> the the report is attached. Total 5\n> See you on Friday the 12th"),
    "Friday the 13th": mail("Hi Tim,\n\nlet's watch Friday the 13th tomorrow, Friday or Saturday. I had had no time before that.\n\nSam"),
    "French": mail("Bonjour Tim,\n\nnous nous voyons le mardi 12 janvier à dix heures. Merci pour tout.\n\nSam"),
}

TRICKY = {
    "Friday 12 may": mail("Hi Tim,\n\nFriday the 8th may be better, or Friday 24/7 support, or Friday 9/5.\n\nSam"),
    "no dates": mail("Hi Tim,\n\non Friday 5th Avenue is closed, and on Monday 3rd graders visit. It is on Friday 10.30, the 1st time.\n\nSam"),
    "Mars and march": mail("Hi Tim,\n\nthe sun 12 times brighter, we march 31 people.\n\nSam"),
    "a phone and a version": mail("Hi Tim,\n\ncall +49 170 5550142, version 2.4 - 1 = beta, room 12-14, 5 - 3 weeks.\n\nSam"),
    "algebra": mail("Hi Tim,\n\nif n x 3 + 2 = 14 then n is 4, and 2 + 3 = 4 + 1.\n\nSam"),
    "units": mail("Hi Tim,\n\n2 x 500 g = 1 kg, 3 x 40k = 120k, 4 x 500 = 2k.\n\nSam"),
    "rounded": mail("Hi Tim,\n\nLamp 19.99\nArm 49.99\nTotal 70\n\nand 1/3 each: 33%\nTeam A 33%\nTeam B 33%\nTeam C 33%\nTotal 100%\n\nSam"),
    "total of totals": mail("Hi Tim,\n\nRooms 300\nFood 120\nTotal 420\n\nBus 80\nTotal 80\n\nGrand total 500\n\nSam"),
    "a number in the heading": mail("Hi Tim,\n\nOrder 4471, 40 dollars already paid\nLamp 40\nArm 120\nTotal 200\n\nSam"),
    "total before tax": mail("Hi Tim,\n\nLamp 40\nArm 120\nTotal incl. tax 190\n\nSam"),
    "deposit": mail("Hi Tim,\n\nRent 900\nDeposit 500\nTotal 1400\n\nSam"),
    "code": mail("Hi Tim,\n\nuse row[name] and `[date]`, then run it with {name}.\n\nSam"),
    "Hi Mum": mail("Hi Mum,\n\nsee you soon.\n\nSam", to="Linda Baker"),
    "Dear Hiring Manager": mail("Dear Hiring Manager,\n\nI am writing about the job.\n\nSam", to="Julia Weiss"),
    "Hi Tom here": mail("Hi Tom here, I got a new number.\n\nTom", to="Tim Baker"),
    "a name it does not know": mail("Hi Ziggy,\n\nsee you soon.\n\nSam", to="David Jones"),
    "a Cyrillic name": mail("Hi Ivan,\n\nsee you soon.\n\nSam", to="Иван Петров"),
    "by family name": mail("Dear Mr Baker,\n\nthank you.\n\nSam"),
    "tomorrow, a list": mail("Hi Tim,\n\nI can do tomorrow, Friday or Monday. If not tomorrow, Friday is fine. Heute, Freitag und Montag geht auch.\n\nSam"),
    "Freitag morgen": mail("Hallo Tim,\n\nFreitag morgen um 9 passt mir gut, am Montag, den 4. auch.\n\nSam"),
    "attached soon": mail("Hi Tim,\n\nnothing is attached yet, I will send the file tomorrow. If something is missing in the attached list, tell me.\n\nSam"),
    "attached yesterday": mail("Hi Tim,\n\nthe file attached to my last mail was the old one.\n\nSam"),
    "a link instead": mail("Hi Tim,\n\nthe report is attached here: https://files.example/report\n\nSam"),
    "no mail at all": dict(body="see attached", to=[], subject=None, files=[], cc=[]),
    "empty": mail(""),
    # found by the checker of this lane: each of these was marked once
    "a list with quantities": mail("Hi Tim,\n\n" + "\n".join(f"{n % 7 + 2} x part {n}.{n + 10}" for n in range(3, 19)) + f"\nTotal {sum((n % 7 + 2) * (n + (n + 10) / 100) for n in range(3, 19)):.2f}\n\nSam"),
    "quarters": mail("Hi Tim,\n\nQ1 100\nQ2 120\nQ3 90\nTotal 310\n\nSam"),
    "another total": mail("Hi Tim,\n\nFlights 400\nHotel 350\nTotal budget 1000\n\nSam"),
    "what is left": mail("Hi Tim,\n\nIncome 5000\nRent 1200\nFood 600\nTotal 3200\n\nSam"),
    "no-break spaces": mail("Bonjour Tim,\n\nTable 1\u00a0200,50 €\nChaise 349,00 €\nTotal 1\u00a0549,50 €\n\nSam\n\nLe ven. 18 déc. 2026 à 15:00, Tom a écrit\u00a0:\nthe the report is attached"),
    "French and Spanish accents": mail("Bonjour Tim,\n\nil a à peine le temps. Para él el plan es bueno.\n\nSam"),
    "years long ago": mail("Hi Tim,\n\nin 2019 we met on Friday, 14 June. The town was founded on Friday, 13 October 1307.\n\nSam"),
    "brackets": mail("Hi Tim,\n\npress [Enter]. [Full disclosure: I work there] [Last updated in May] [Nachtrag: das Fest ist um acht]\n\nSam"),
    "numbered things": mail("Hi Tim,\n\nthe team of five (2025) won, and question five (10) was hard.\n\nSam"),
    "other units": mail("Hi Tim,\n\n1920 x 1080 = 2 MP, and about 20% of 450 is 100.\n\nSam"),
    "thanks for the attached": mail("Hi Tim,\n\nthanks for the attached file. I got the attached letter from Ana.\n\nSam"),
    "Hi Bill": mail("Hi Bill,\n\nsee you.\n\nSam", to="William Smith"),
    "Hi Toni": mail("Hi Toni,\n\nsee you.\n\nSam", to="Anton Huber"),
    "only the family name": mail("Hi Sue,\n\nsee you.\n\nSam", to="s.martin@acme.example"),
}

# Mistakes only a model sees: (the mail, words that have to be marked)
WORDS = {
    "spelling": (mail("Hi Tim,\n\nI did not recieve the invoice yet. Can you send it again?\n\nBest,\nSam"), "recieve"),
    "wrong word": (mail("Hi Tim,\n\nthe team left there laptops in the meeting room, please lock it.\n\nSam"), "there"),
    "two times": (mail("Hi Tim,\n\nthe demo is on Monday at 3 pm in room 4. Please set up the screen before.\n\nSee you at the demo on Monday at 4 pm!\n\nSam"), "pm"),
    "a missing word": (mail("Hi Tim,\n\nI wanted to ask whether you could please the contract by Monday.\n\nSam"), "please the contract"),
}
