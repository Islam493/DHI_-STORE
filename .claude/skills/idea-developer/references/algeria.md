# Algeria: facts to start from

Collected in December 2026. Prices, rates, rules and API access change; re-check whatever the decision rests on. "Vendor" means a company with something to sell wrote it. "Code" means read in a public package, not in official documentation, and not tested on a live account.

## Money

- The dollar really paid is far above the official rate: about 254 DZD on the parallel market on 7 December 2026 ([algerie360](https://www.algerie360.com/marche-parallele-dollar-euro-alger-devises/)); in August 2026 about 133 official against 239 parallel ([helpyotek, vendor](https://www.helpyotek.com/fr/blog/prix-publicite-en-ligne-algerie)). Ask the user for their own rate before any calculation.
- Cash on delivery dominates e-commerce, about 95% by one estimate ([algeriatech.news](https://algeriatech.news/fr/algeria-ecommerce-cod-cash-on-delivery-digital-shift-2026-fr/), single source).
- Three to five weeks can pass between buying stock and being paid by the courier ([dz-ecom, vendor](https://dz-ecom.com/en/blog/paiement-livraison-cod-algerie-reduire-taux-retour)). Any plan needs that money.
- How many people sell online with cash on delivery is unknown; no reliable count was found, so do not build a plan on a market size. The nearest official number is merchants on the online card platform: 1,004 at the end of June 2026, up 55% in a year ([APS](https://www.aps.dz/economie/commerce-et-service/msip5jny-%D8%B9%D8%AF%D8%AF-%D8%A7%D9%84%D8%AA%D8%AC%D8%A7%D8%B1-%D8%A7%D9%84%D8%B0%D9%8A%D9%86-%D9%8A%D9%88%D9%81%D8%B1%D9%88%D9%86-%D8%AE%D8%AF%D9%85%D8%A9-%D8%A7%D9%84%D8%AF%D9%81%D8%B9-%D8%B9%D8%A8%D8%B1-%D8%A7%D9%84%D8%A7%D9%86%D8%AA%D8%B1%D9%86%D8%AA-%D9%8A%D8%AA%D8%AC%D8%A7%D9%88%D8%B2-%D8%B9%D8%AA%D8%A8%D8%A9-%D8%A7%D9%84%D8%A7%D9%94%D9%84%D9%81), figures from GIE Monétique).

## Couriers

- Many couriers run on the same platform, EcoTrack, each on its own subdomain; one public package lists 82 of 101 couriers on it (code, `dzship`). One integration can cover many companies.
- EcoTrack can report where the parcel's money is, not only that it was delivered: with the driver, with the company, ready to collect, paid (code, `@mostajs/ecotrack`: `livre_non_encaisse`, `encaisse_non_paye`, `paiements_prets`, `paye_et_archive`; 50 requests a minute). Yalidine and Guepex have a payment status too (code, `yalidine`).
- Popular courier packages flatten all of these to "delivered", so products built on them do not see late payouts.

## Ads

- Meta: managing other people's ad accounts from an app needs Advanced Access, business verification and app review ([Meta docs](https://developers.facebook.com/documentation/ads-commerce/marketing-api/get-started/authorization)). Without an app, a client can add your business portfolio as a **partner** on their ad account, keep ownership, and remove it any time ([guide](https://www.leadsie.com/blog/give-meta-business-portfolio-access)). Good enough for a first group of clients.
- TikTok has an official connection for AI agents that can create campaigns; authorization lasts 30 days ([TikTok](https://business-api.tiktok.com/portal/docs/tiktok-ads-mcp-server/v1.3)).
- Snapchat's official connection was read-only when it launched in August 2026 ([MediaPost](https://www.mediapost.com/publications/article/417048/)).
- The platforms are building their own assistants. What they cannot see is the delivered and paid order, the stock, and the cash held by the courier.

## Law and payment

- Personal data: law 18-07, amended by 25-11 on 24 July 2025. Expect a declaration or authorization from the ANPDP, consent, a data protection officer, registers, and authorization to send data abroad ([Gide](https://www.gide.com/en/news-insights/protection-of-personal-data-focus-on-algerian-regulations/)). Penalty figures differ between sources. Store the minimum: amounts, wilaya, status; names and phones only if the product cannot work without them.
- Collecting payment: CIB and Edahabia through a local gateway such as Chargily (live mode needs verification; automatic monthly renewal was not confirmed), or a manual transfer for the first clients. Direct SATIM integration takes weeks.
- Foreign app stores and card processors: check that they pay out to Algeria before building on them.

## Customers

- First contact is Facebook, TikTok, WhatsApp and phone. Short voice notes in Darija work better than long pages for beginners.
- Direct quotes from Algerian customers are hard to find with a search engine: most of the talk is in closed groups and comments. Plan ten conversations early.
