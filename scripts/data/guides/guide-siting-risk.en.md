---
slug: guide-siting-risk
lang: en
title: Battery Storage Noise and Siting Risk in Japan | ScienceX
h1: Noise, Hazard and Siting Risk for Grid-Scale Battery Storage in Japan
description: Battery storage in Japan: night-time noise, flood risk (EAL), DC-side O&M gaps, insurance and site checks before buying.
columns: en/column-four-labels, en/column-noise, en/column-hazard-eal, en/column-om, en/column-bess-insurance, en/column-buyer-check
published: 2026-11-22
modified: 2026-12-30
---

## @tldr

- The usual sources of trouble at a storage site are cooling-fan and PCS noise that does not stop at night, flood and landslide hazard, the gap over who fixes the DC side when the plant stops, and how the insurance is built.
- O&M is a design matter before COD, not something to think about afterwards, and for noise, machine layout and walls are hard to change once the plant is built.
- The way to check is on paper: a night-time noise prediction, inundation depths by probability, the as-built documentation for communications, and the evidence trail you will be asked for after an incident. A seller's explanations are claims, not facts, until they are on third-party paper.

## Start with the map — size, siting and tax can't be chosen separately

For one and the same battery, four separate laws — the Electricity Business Act, the Local Tax Act, the depreciation rules, and the City Planning Act with the Agricultural Land Act — each attach their own label, each for a different purpose.

The labels pull in different directions, so size, siting and tax have to be set together, as a single triangle, not one at a time. The column lays out the whole map for a ~2 MW / 8 MWh unit; the chapters below take the site-level risks one by one.

more: Read more → [Regulation, tax and siting for grid-scale battery storage plants — Four laws, four separate labels](/en/column-four-labels)

## Noise — the night-time standard is what gets missed

Battery cells themselves make no noise. The sound comes from the cooling systems that keep the cells at temperature, and from the fans inside the PCS. Published spec sheets give examples of 75 dB or less at 1 m for a battery container and 65 dB at 10 m for a PCS. The more machines you line up, the higher the combined level. Even for the single PCS in our example, the sound needs about 100 m to fall to 45 dB, the night-time target.

Grid-scale batteries run 24 hours, and "shut down at night" effectively isn't an option. A cooling unit's fan is a regulated “specified facility” under the Noise Regulation Act if its motor is 7.5 kW or more (3.75 kW or more under Shizuoka Prefecture's ordinance), and daytime standards of 45–70 dB tighten to 40–65 dB at night. For a battery storage plant, the notification under the Noise Regulation Act goes not to the city but to the national government's regional industrial safety office, and work cannot start until 30 days after it is accepted. Notifications under prefectural or city ordinances are separate, so ask the city.

There are four measures to weigh at the design stage: low-noise equipment, layout, sound barriers, and operating-hour control (a last resort, because of the revenue impact). Boundary levels can be predicted with an ISO 9613-2 simulation. And the biggest reason noise problems escalate is insufficient explanation — hold briefings, set up a contact point, and monitor after start-up. How far around the site you must explain differs by city: 100 m in Hamamatsu, about 300 m in Fukushima.

more: Read more → [Noise at battery storage plants — where the sound comes from, and how many decibels are allowed at night](/en/column-noise) / [Paperwork and lead times before construction](/en/column-noise-schedule) / [Measuring noise at a battery storage plant](/en/column-noise-measure)

## Hazard — measure Expected Annual Loss, not the color on the map

A flood hazard map is a life-safety (evacuation) map under the Flood Control Act; what it draws is the worst case at an annual exceedance probability of 1/1000 or less. Use its colors as a yes/no filter and you don't remove risk, you just trade it for another one, such as hillside sites with landslide risk and earthwork.

MLIT publishes flood risk maps that show the depth of water on the same land for rain that comes once in 10, 30, 50 and 100 years, plus the river's planned scale (108 river systems, mainly rivers the national government manages). Combined with the damage ratios in the national flood-control manual (the Flood Control Economic Survey Manual, July 2025 edition), a location hazard becomes an expected annual loss (EAL) in yen. In our example calculation (2 MW / 8 MWh, a rebuild cost of ¥576 million, illustrative probability bands for a riverside site), the EAL comes to about ¥26.7 million a year; raising the equipment base by 1 m cuts it by about 60%, to about ¥10.4 million a year.

Two zones stay out however you quantify them: the building-collapse inundation zone and the Special Landslide Hazard Zone. When a candidate address arrives, check those two first on the Overlay Hazard Map; if it falls inside, stop there. A site that survives is checked against 12 items on maps in a single day.

more: Read more → [Measure the disaster risk of a battery storage site by expected annual loss (EAL)](/en/column-hazard-eal) / [A 2MW battery storage plant by a river, in yen](/en/column-hazard-eal-calc) / [Checking one candidate battery storage site in one day](/en/column-hazard-eal-check)

## When the plant stops, who fixes it — the O&M gap

Four parties are involved: the operating company (aggregator), the licensed chief electrical engineer, the equipment manufacturers and the maintenance company. The aggregator faces the market on the assumption the equipment is running, the chief engineer supervises safety, and each manufacturer looks only inside its own equipment. The law includes the battery side in that supervision, but supervising is not repairing: fixing the batteries or the PCS is not among the engineer's duties. The job of first working out whether the battery, the PCS or the EMS is at fault stays empty unless the maintenance contract names someone.

Communications are the most exposed. A "comms fault" on the EMS means different instructions depending on whether the router or the fiber line went down, and if the as-built documentation was never handed over, no one can fix it at the moment of failure. If a fire, smoke, gas or temperature alarm came up before the line was lost, or if you cannot tell, call 119 (the fire service) before anyone tries to fix it. If you are far away, call the fire headquarters of the plant's town, on a number noted in advance, because 119 connects to the fire service near the caller. If you do not have that number, call 119.

A stop costs more than lost trading. By our calculation, a 2 MW plant stopped for one day loses about ¥190,000–¥510,000 of revenue at November 2026 levels. In the capacity market, maintenance filed in advance as a planned outage counts at parity, while a sudden unplanned outage counts at 5x (excluding normal nights and holidays). O&M is a design matter before COD; in practice, start assembling it roughly six months before interconnection.

Sources: Based on “Balancing Market Trading Results Data” by Electric Power Reserve eXchange (EPRX), processed by Science X Inc. On 26 and 27 December 2026 and 2 January 2027 we corrected the revenue figures from our calculation (see "[Where, and how much, can a 2MW battery storage plant earn?](/en/column-bess-earnings)").

more: Read more → [Maintaining and replacing equipment at a battery storage plant ― when it stops, who fixes it?](/en/column-om) / [What a battery storage plant loses when it stops](/en/column-om-downtime) / [When a battery storage plant loses communications, who fixes it?](/en/column-om-network)

## Insurance — six layers, and keep the evidence

The "movables + business interruption" package used for solar may fall short as it stands. Whether a storage plant's main equipment falls within a movables policy is decided by the "items not covered" clause in the policy wording, so ask to see that clause before requesting a quote. For the operating phase, get quotes for six covers: property, machinery, business interruption, liability, cyber and theft.

Set the sum insured at the rebuild (replacement) cost, not market value. If it falls short, proportional indemnity cuts the payout: a 2 MW / 8 MWh plant costs about ¥576 million to rebuild (the national average for subsidised projects in fiscal 2025), and insuring it for ¥400 million pays only about ¥139 million on a ¥200 million loss.

The other pressure point is timing. Insurers pay once the cause and the amount of loss are confirmed, and at Moss Landing in the US (fire in January 2025) the investigation into the cause was still going on in September 2026, about 1 year and 8 months later. From before any incident, keep BMS and EMS records, operating and maintenance records and camera footage outside the plant; decide how many years to keep to match the manufacturer's warranty terms and what the insurer asks for. On the hazard side, damage from earthquakes, volcanic eruptions and tsunamis is outside the basic cover of commercial fire insurance, as are fires and water caused by them; filling the gap requires an earthquake-risk endorsement.

more: Read more → [Insurance for battery storage plants ― get quotes for six covers, and submit seven items](/en/column-bess-insurance) / [The sum insured for a battery storage plant](/en/column-bess-insurance-amount) / [After an accident at a battery storage plant, until the insurance money arrives](/en/column-bess-insurance-claim)

## Before you buy, check on site — neighbors, noise, delivery, ground

This is the domain most often missed in desk-based document checks and most bitterly disputed after purchase.

For community consent, open up "we've briefed them": when, to whom, what was explained, with invitations, attendance records, minutes and consent forms — and whose consent it is. For noise, a cutoff like "◯ m from a home and I can buy it" doesn't work. Look instead at three things: a predictive calculation against the night-time standard, whether the mitigation is folded into design and cost, and evidence of resident briefing and adjacent landowners' consent (we found no national law that requires this consent; some cities ask for it under their own rules). There are two walk-away lines. One is a city or town ordinance that bans battery storage plants at that spot. Takatori Town in Nara Prefecture has banned them within a radius of 100 m of a house where people live since 16 September 2026. The other is a night-time exceedance that mitigation can't fix. Ask the city or town first whether it has a rule on distance from homes.

Check the delivery route too (large battery containers weigh tens of tons and travel on 16-m-class trailers; one 2,000 kVA transformer weighs about 5 to 6 tons), the ground and hazards, and dated site photos. Only when coordinates, parcel number, photo and actual conditions all match can you talk about "that land."

more: Read more → [Is that “accepted” status real? — check the grid rights on paper before you buy](/en/column-buyer-check)

## @next

- **If you are buying** — projects that hold a connection study response are for sale on Chikudensho Market, open to view without registration: project name, prefecture and city, scale, voltage, how to buy, procedural stage, expected start of operation and photos. We show the distance to occupied buildings for each project.
  → [See projects on Chikudensho Market](https://dealroom.scix.co.jp/en)
- **If you are selling** — we either buy the project ourselves or introduce you to a buyer. We take projects that hold a connection study response, rights with interconnection approval, and operating storage plants. We do not buy or lease land alone.
  → [Request a free sale valuation](/en/contact?intent=seller)

## @faq

### How loud is a grid-scale battery storage site?

Published spec sheets give examples of 75 dB or less at 1 m for a battery container and 65 dB at 10 m for a PCS. For the single PCS in our example, the sound needs about 100 m to fall to 45 dB at night, and more units need more distance. Night-time limits are 40–65 dB.

more: Read more → [](/en/column-noise)

### How do you prevent noise trouble at a battery storage site?

Weigh four measures at the design stage — low-noise equipment, layout, sound barriers and operating-hour control — and check the boundary level with a simulation. Walls and layout are hard to change once the plant is built. Since insufficient explanation is the biggest reason disputes escalate, hold briefings, set up a contact point and monitor after start-up.

more: Read more → [](/en/column-noise)

### Can a site inside a flood hazard area still be used?

Color alone doesn't decide it. Read inundation depths by probability from the multi-stage maps and compare the EAL with the cost of raising the site and the insurance terms. The building-collapse inundation zone and the Special Landslide Hazard Zone, however, are a veto.

more: Read more → [](/en/column-hazard-eal)

### What insurance does a battery storage plant need?

The solar "movables + BI" package may fall short as it stands; whether the plant's main equipment is covered is decided by the "items not covered" clause. Get quotes for six covers (property, machinery, BI, liability, cyber, theft) from two or more agents or brokers that have insured batteries before, with the sum insured at the rebuild cost.

more: Read more → [](/en/column-bess-insurance)
