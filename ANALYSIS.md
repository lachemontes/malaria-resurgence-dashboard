# How this analysis was built

## The question, and why it took a few tries to get here

I started from a broader idea: build a dashboard about neglected tropical diseases in Latin America, with Chagas disease as the focus given how prevalent it is in the region and specifically in Colombia. That idea did not survive contact with the data. OWID's own NTD dataset turns out to be a single aggregate count of "people requiring interventions," not broken down by disease, and Chagas is not part of the WHO preventive chemotherapy program that dataset tracks in the first place. Real Chagas mortality data exists (I found solid national studies for Brazil and Colombia), but it lives in academic papers and the IHME results tool, not in a clean downloadable CSV. Rather than force a dashboard onto data that could not honestly support it, I switched to malaria, which has clean, WHO-sourced, country-level incidence data going back to 2000 with good Latin American coverage, including Colombia.

## Why resurgence, not another gap score

Every other dashboard in this portfolio asks some version of "how does this country compare to others, given some predictor." Malaria incidence data suggested a different, more interesting question for a country like Colombia, which nearly eliminated malaria in the mid-2010s and has since seen incidence climb back up. That is a within-country story, not a cross-country comparison, so I built `compute_resurgence()` to find each country's own historic low point and measure how far it has moved from that point, rather than measuring it against any other country or a fitted model.

## Why the resurgence threshold is a judgment call, and I say so

A resurgence ratio above 2 (recent incidence at least double the historic low) is flagged in the dashboard. I chose that number because it comfortably separates the kind of ordinary year-to-year noise malaria surveillance data has from an actual rebound, but it is not derived from a statistical test or a standard in the field. I labeled it explicitly as a judgment call in both the code and the dashboard UI, rather than presenting it with false precision.

## Why the temperature correlation section is exploratory, not predictive

The person I built this for asked, reasonably, whether we could predict malaria increases from climate change data. I pushed back on that framing, and I want to record why here, not just in the conversation where it came up.

Malaria incidence and temperature anomaly both have a trend over the same 25 years, for largely separate reasons. Malaria trends are driven mostly by control program funding, insecticide and drug resistance, and population movement into risk areas, Colombia's resurgence, for instance, plausibly has more to do with funding cuts and migration pressure from Venezuela than with temperature. Temperature anomaly has a trend because of global warming. Two variables that both trend upward or downward over the same years will show a correlation whether or not one has anything to do with the other. A regression that treats this as prediction would be modeling the shared trend, not a real relationship, and would look more rigorous than it actually is.

Instead, `compute_temperature_correlation()` computes a plain per-country Pearson correlation, requires a minimum number of overlapping years before including a country at all, and the dashboard carries an explicit warning that a correlation here is a starting point for a question, not an answer. I think this is the more defensible choice for a portfolio piece: a model that overclaims what it can show is a bigger risk to credibility than a modest, honestly-labeled exploratory panel.

## Why the clustering features are different again

Clustering here groups countries by historic low level and resurgence ratio, derived features specific to this dataset's shape (a long time series per country), not the level-versus-income features from the health equity dashboard or the level-versus-growth-rate features from the EV transition dashboard. Each dashboard's clustering answers a question that only makes sense given what that dataset actually contains, rather than applying one fixed template to three different topics.

## What I'd change with more time

- Bring in a variable that actually proxies control program funding or disruption (for example, health expenditure data, or a marker for migration crises) to see whether it explains resurgence better than temperature does.
- Extend the "Latin America" definition, currently a hardcoded list, into something sourced from an authoritative regional classification, so it does not need manual maintenance if OWID adds new countries or codes.
- Look at malaria incidence alongside reported funding for the President's Malaria Initiative or Global Fund disbursements by country, which would let the dashboard say something closer to the real driver of resurgence than temperature alone can.

## Why Africa was added as a direct comparison, not just more data

Adding African countries without changing anything else would have buried them in a chart already built around Latin America's much smaller scale. Africa carries the large majority of the world's malaria burden, its incidence values are often an order of magnitude higher than Latin America's, so a shared scale that made Latin America's resurgence visible would flatten Africa's numbers into an undifferentiated block at the top, and vice versa. Section 1 exists specifically to make that scale gap visible before anything else, so the resurgence and clustering sections that follow are not read as if the two regions were playing the same game at different volumes.

## Why comparison_region, not two separate boolean flags

I could have kept `is_latin_america` and added `is_africa` as a second boolean column. I used a single `comparison_region` categorical column instead, because a country cannot honestly belong to both groups, and two independent booleans would allow that inconsistency to exist in the data even if the app never surfaced it. A single categorical field enforces the constraint at the data level, not just in the UI.
