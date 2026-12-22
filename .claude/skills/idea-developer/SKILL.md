---
name: idea-developer
description: Develop a rough app, SaaS, product or business idea as far as it will go. Hunts the real problem in Algeria and other countries with links, maps rivals and tries hard to disprove the gap, borrows mechanisms from apps in other fields, grows the idea through many variants, does the money math with a tested script, lists risks and law, sets a cheap test with pass and fail numbers, and builds a clickable prototype. Use it whenever the user shares, pitches, or wants to improve, develop, validate or compare an idea, asks whether there is competition, what to build, or how to reach a monthly income, or wants ideas from around the world, even if they never say "validate" (عندي فكرة، طورلي الفكرة، فكرة تطبيق، كاين منافسة؟، حلل المنافسين، واش نبنيو، كيفاش نوصل لـ 3000 دولار فالشهر، développe mon idée, étude de marché). For bringing a proven foreign product to Algeria use usa-to-algeria.
---

# Idea developer

Turn "I have an idea" into something the user can decide on: what people really suffer from, who already solves it, what is still open, what the product does on day one, what it has to earn, and the cheapest way to learn whether anyone pays.

## Stance

- **The user's idea is the brief.** Develop what they said, in their words. If they rejected an earlier idea, it stays rejected, even in a new costume. Your own favourite idea is not the job.
- **Try to kill it early.** An idea that survives an honest attack is worth months of work; one that was only praised is a trap. The user is about to spend their own money.
- **"Not found" is not "does not exist".** Say what you searched and that you did not find it. A gap you believe in gets the hardest search, because you want it to be true.
- **Vendors are not customers.** A company's blog saying a problem is huge is an advert. Label it.
- **Numbers come from the script or from a source**, never from a feeling. Mark guesses as guesses.
- **Open a link before citing it**, and never write one from memory. A documentation address recalled that way turned out to belong to a spam page.

Keep running notes in the scratchpad: idea card, evidence table, rival table, links. Research runs long, and links that live only in the conversation get lost.

## 1. Idea card

Write it before searching, from the user's own message:

- who it is for, and the moment they feel the pain
- the pain in the user's words, quoted
- what those people use today (notebook, Excel, WhatsApp, a rival, nothing)
- each question the product must answer for them, as a list; these become the screens later
- what the user already said no to
- what the user already owns that helps: a store, customers, data, code, an audience

Ask only if two readings lead to different products. Otherwise pick one, say which, and go on.

## 2. Hunt the problems

Look in Algeria and in at least five other countries, in the local language. Read `references/problem-hunting.md` for where to look, search patterns and the evidence grades.

One row per claim: problem, exact words, who says it (customer, official, press, vendor), country, date, link. Then rank by how often it appears, what it costs, and who says it. If no customer is quoted anywhere, write that at the top of the findings: it means the first test must be conversations. For merchants' tools, `scripts/app_reviews.py` collects reviews with the store, country, date and link.

The same pain in several countries with different words is the best sign you will get from a desk. A pain that only software vendors describe is the weakest.

## 3. Map the rivals, then attack your own gap

Three rings: tools in the same country, the same model abroad, and the big platform that could add it as a button. For each one: what it says it does, price, what you did not find, link and date.

Then the attack. For every gap you believe in:

1. Describe the function in plain words, not in your product's name.
2. Search it in the local language, in French or English, and as a developer would name it.
3. Look where new tools appear first: ad libraries, app stores, changelogs, GitHub, package registries. Inside a marketplace, search local names (carriers, cities, payment brands), not only the function: a direct local rival that a dozen web searches missed showed up on the first one of these.
4. Open the closest rival's own site and search every page in its sitemap for the words of your gap, in each language it uses. Read its blog too: a problem a rival explains well is one it can build for next.
5. If anything claims it, the gap is gone or narrower. Rewrite it and attack again.

Check the price of the function abroad as well. When someone gives it away free, it cannot be what the user charges for.

Show the result as one table: rivals in rows, functions in columns, each cell "says yes", "partly" or "not found". Under it: these are claims seen on a date, not tests.

When every feature is taken, the opening is often in the starting point (goal instead of data), the moment (each morning, one decision), the customer nobody serves well (beginners), or the service around it. That is a real opening, and easier to copy, so say so.

## 4. Borrow mechanisms, not features

Pick four to six products from other fields that solve the same human problem: being lost, being late, being afraid of a wrong decision. Navigation, budgeting, fitness, games, banking. For each: the mechanism, why it works there, and whether that reason holds here. Drop the ones whose reason does not hold.

## 5. Grow the idea

Read `references/grow-the-idea.md`. Produce at least twelve variants with the moves listed there, one line each, fast. Score the best five on the scorecard, keep one lead and one fallback, and write the lead as:

- one sentence a customer would repeat to a friend
- the smallest thing it does on day one that is useful alone
- what it refuses to do
- what is hard to copy a year from now, honestly ("little" is an acceptable answer)

## 6. Money

Run `scripts/unit_economics.py` (see `--help`): `saas` for subscriptions, `goal` and `product` for goods. Compare at least three prices, pass `--churn` and `--new`, and mark guesses with `--assumed`. Two results matter most:

- customers needed as a share of the customers who can be reached
- the ceiling: new customers a month divided by the share who leave. If the target is above it, the plan never arrives, however long it runs. Change price, churn or channel before anything else.

Convert at the rate the user really pays, not the official one.

## 7. What can stop it

Check these before the user falls in love with the build: permission to use the data or API, platform review, data protection law, getting paid, dependence on one company, and who is blamed when it goes wrong. For Algeria start from `references/algeria.md`, which is dated; re-check anything the decision rests on.

For each blocker name the route that works this month, even if it is manual.

## 8. The cheapest test

Before any code: a test that costs days, reaches strangers, and asks for money or real effort. Doing the job by hand for a few customers beats a survey. Write the pass and fail numbers **before** it starts, with what happens at each: build, change the offer, stop.

## 9. Make it real

Build a clickable prototype when it helps the user judge the idea or show it. One screen per question from the idea card. Drive it from a calculation, not typed-in numbers, and check that the totals agree. Label sample data as sample data, and say plainly what is not connected.

## 10. Deliver

Lead with the verdict. Then: the idea in one sentence, the rival table, the strongest problems with links, how it works, price and customers needed, risks, the test, and what you could not verify. Use the user's language at the user's level.

End with one question: the next decision that is theirs.

**Where it lives.** The method can go in a repository. The user's name for the product, price, gap and rival analysis are private: put them in a private page or file, and check whether a repository is public before writing any of it there. Leave a pointer in the project notes.

## Limits

- No invented quotes, market sizes, testimonials or rivals.
- No accounts, forms, messages or purchases while researching.
- Downloaded packages are read, never run.
- Launching ads, spending, messaging people and publishing are the user's decisions; prepare them and ask.
- If a site is blocked, say the finding came from a search summary, finish what does not need it, then ask for access.
