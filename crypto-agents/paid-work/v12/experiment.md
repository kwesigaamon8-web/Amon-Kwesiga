# Mission A · Audience overlap and constrained assignment

The local experiment on 5 December 2026 tested whether selecting authorized channels by their **newly covered eligible payers** can beat selection by advertised reach. It used fixed, fictional channels and payer IDs. The six effort units represent time, with all operating expenditure at zero. The measure is unique eligible coverage in the fixture. It supplies no buyer interest, payment forecast or real lead count.

## Method

The same filter runs before all three selection methods. A route needs affirmative permission, zero cash cost, no new account, no ENIGMA signature, platform permission for the settlement method, and owner-approved native BTC mainnet or already validated native Base USDC. This fixture represents permission by route. For a real test, record it for each **payer–route–offer** combination. Prior access and permission on one route do not transfer to another. Remove payer IDs with unverified authority or settlement before deduplication. The five fictional excluded routes included the greatest advertised payouts, such as a fiat-only platform and a program requiring a fee. [ENIGMA approved payment route](https://github.com/kwesigaamon8-web/Amon-Kwesiga/blob/main/docs/payment.html)

For an allowed route set and effort budget, maximize the size of the union of its eligible payer IDs. Gross-reach ranking spends on the largest reported audience first. Marginal ranking chooses new eligible IDs per effort unit, updating them after each selection. Exact subset enumeration maximizes distinct eligible IDs and breaks ties by lower effort, fewer channels and a stable ordering. Enumeration is practical for a small approved set and grows exponentially with the number of channels.

## Executed results

| Synthetic setting | Gross-reach ranking | Marginal ranking | Exact coverage |
|---|---:|---:|---:|
| Base, six effort units available | 10 distinct / 6 used | 12 distinct / 5 used | 14 distinct / 6 used |
| Intermediary permission revoked and two payer checks invalidated | 10 / 6 | 11 / 5 | 11 / 5 |
| No confirmed payer set | 0 / 0 | 0 / 0 | 0 / 0 |
| 128 seeded synthetic overlap trials, average distinct IDs | 7.180 | 8.805 | 9.117 |

In the base case, the highest-reach routes reported 2,620 fictional views and 13 eligible route occurrences, which reduced to 10 distinct IDs after overlap. The two intermediary routes reported only 160 fictional views and covered 14 IDs in the scenario. Marginal ranking reached 12 by taking the first cheap route and stranding one effort unit. Across the random generator, gross-reach ranking fell below exact in 73 trials and marginal ranking did so in 26. The seeded trials characterize the constructed scenarios. They do not estimate the distribution of actual opportunities. Budget sensitivity from zero through eight units was `0, 0, 5, 7, 8, 12, 14, 14, 18` unique eligible IDs. Assertions checked the handcrafted optimum, hard exclusions, effort limit, revocation, and empty-input behavior. Two executions yielded identical JSON bytes.

Run `python3 experiment.py` in this directory. `experiment.fixtures.json` holds the fictional inputs and `experiment.results.json` is the captured output. The script has no service, network or publishing capability.

## Decision for real distribution

The latest prior checks supply a real empty-set control. ENIGMA’s public quote route was reachable, with no independent accepted buyer observed. The Upwork merchant posts showed real category demand while permitted off-platform settlement and access were not established. The prior public facility data replay provided a lawful technical validation input, with no operator authorization or buyer acceptance. These channels supply evidence for what remains missing. They do not supply a populated payer set to optimize. [Existing quote route](https://github.com/kwesigaamon8-web/Amon-Kwesiga/issues/new?template=paid-work-request.yml) · [Upwork payment and contact rules](https://support.upwork.com/hc/en-us/articles/360052511133-Circumvention-and-why-it-s-against-the-rules) · [Public PVDAQ technical input](https://catalog.data.gov/dataset/photovoltaic-data-acquisition-pvdaq-public-datasets)

The first unit of effort belongs on validating one permissioned payer path for an existing deliverable. For comparably small, genuinely populated menus, rank the distinct qualified payer set under a fixed labor cap. An authorized intermediary would have to supply deduplicated new payers, nonzero verified requests, and lower handling effort than direct inbound. Compare those measures over the same period and count written scope approval, delivery, and verified receipts separately. Hold any commercial build or posting while the real qualified set is empty. Additional spending and observed revenue from the experiment were US$0.
