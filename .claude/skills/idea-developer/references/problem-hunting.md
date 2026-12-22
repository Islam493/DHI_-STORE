# Problem hunting

## Evidence grades

| Grade | Who says it | What it can carry |
|---|---|---|
| A | A customer in their own words: review, comment, forum, interview | That the problem is felt |
| B | Official or primary: law text, API docs, statistics office, the product itself | A fact |
| C | Independent press or research | A fact, with the outlet named |
| D | A company that sells the solution | That someone thinks it will sell |
| E | Your own inference | Nothing alone; write it as an inference |

A problem is "supported" with two or more A, B or C from different places. With D only, call it a signal and plan conversations.

Reviews need care: five-star ones posted in one burst are usually asked for by the seller, and unhappy ones cluster around billing and support. Read both ends. What people praise tells you what they were missing.

Keep the exact words. A phrase customers repeat is worth more than your summary of it: it becomes the headline, the ad and the search term.

## Where to look

| Place | What it is good for |
|---|---|
| Low-star reviews of rivals (app stores, Trustpilot, G2, Capterra) | What existing tools get wrong |
| Reviews in the Shopify App Store | Merchants' words with store name, country and date; `scripts/app_reviews.py` filters by country and word |
| Facebook groups, YouTube and TikTok comments | How people really talk; the main source in the Maghreb |
| Forums and Reddit | Long, honest stories, mostly in English |
| Ad libraries | What rivals pay to say, and for how long |
| Job posts | Work people still do by hand and pay for |
| Laws, regulators, sector statistics | What will be forced on the market |
| Public code and packages | What an API really returns when docs are closed |
| Templates and spreadsheets for sale | A problem people already pay to patch |

Several of these need a login or are closed to automated search. Say which ones you could not read.

## Search patterns

Describe the situation, not the product.

- Darija and Arabic: `ما نعرفش شحال ربحت`, `كيفاش نحسب`, `خسرت دراهمي في`, `مشكل مع`, `أحسن برنامج لـ`, `بديل لـ`
- French: `comment calculer`, `problème avec`, `j'ai perdu`, `logiciel pour`, `alternative à`, `avis`
- English: `how do I know if`, `is there a tool that`, `I wish`, `spreadsheet for`, `alternative to`, `why I left`
- Spanish: `cómo saber si`, `plantilla para`, `problema con`, `alternativa a`
- Indonesian or Urdu markets: use the local word for the payment or trade habit first, then the pain

Then once more with the word a professional uses for the same thing. Beginners say "where did my money go", accountants say "reconciliation", developers say "settlement status".

## Choosing countries

Pick countries that share the constraint, not the wealth. For cash on delivery: Morocco, Tunisia, Egypt, Saudi Arabia, Pakistan, India, Colombia, Indonesia. For card-based subscriptions: the US, France, Brazil. One country two steps ahead shows what comes next; one with the same limits shows what survives.

## Stop when

Two new searches in a row add nothing to the ranking. More links after that feel like progress and are not.
