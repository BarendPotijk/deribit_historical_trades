<a name="readme-top"></a>
<br />
<div align="center">
  <a href="https://github.com/BarendPotijk/deribit_historical_trades/">
    <img src="deribit.png" alt="Logo" width="80" height="80">
  </a>

<h3 align="center">Historical Crypto trades</h3>

  <p align="center">
    Gather Cryptocurrency derivative trades using Deribit API v2
    <br />
    <a href="https://github.com/BarendPotijk/deribit_historical_trades/"><strong>Explore the docs »</strong></a>
    <br />
    <br />
    <a href="https://github.com/BarendPotijk/deribit_historical_trades/tree/main/Deribit_derivative_data.py">See code </a>
  </p>
</div>

## Project description ##
The deribit_historical_trades repository gathers cryptocurrency (BTC, ETH and USDC-settled) derivatives traded on the cryptocurrency derivative platform Deribit. 
Historical crypto derivatives trades are publicly available in the Deribit API v2.1.1 under 'https://history.deribit.com/api/v2/public/get_last_trades_by_currency_and_time' using REST requests. 
The history server does not go back indefinitely: when checked on 18 December 2026, the oldest BTC option trade it returned was from 21 November 2024. A period before that gives an empty result, not an error. 
For further information and the documentations see https://docs.deribit.com/#public-get_last_trades_by_currency_and_time. 

## Getting Started ##
To use this script, you will need to have Python 3 and the following libraries installed:

  * requests
  * pandas

## Running the Script ##

  1. Open the script (<a href="https://github.com/BarendPotijk/deribit_historical_trades/blob/main/Deribit_derivative_data.py">Deribit_derivative_data.py</a>) in your preferred Python editor.
  2. Ensure that the required libraries are installed.
  3. Set the query parameters for the API endpoint in the function derivative_data(): <br /> 
     
     ```python
     derivative_data(currency, kind, start_date, end_date, count = 10000) 
     ```
  4. Run the script.

For example:

```python
from datetime import date
from Deribit_derivative_data import derivative_data

trades = derivative_data("BTC", "option", date(2026, 12, 16), date(2026, 12, 17))
```

Running the script itself (`python Deribit_derivative_data.py`) prints the BTC option trades of yesterday as an example.

The result is a pandas DataFrame with one row per trade, oldest first, holding the fields Deribit returns plus the trade time in UTC in the column `date_time`. It is empty when there are no trades in the period.

## Parameters ##

| Parameter | Required | Type | Enum | Description |
| --- | --- | --- | --- | --- |
| currency | true | string | `BTC`<br /> `ETH` <br /> `USDC`| The currency symbol|
| kind | true | string  | `future`<br /> `option` <br /> `future_combo` <br /> `option_combo` <br /> `combo` <br /> `any` | Instrument kind, `combo` for any combo or `any` for all |
| start_date | true | date or datetime object | | The start of the period (inclusive). A date means 00:00 UTC on that day, a datetime is the exact moment|
| end_date | true | date or datetime object | | The end of the period (inclusive). A date means the whole of that UTC day, a datetime is the exact moment|
| count | false | integer | | Number of trades requested per API call, default - `10000`. All trades in the period are returned whatever this is set to |

## Notes ##

* All times are UTC. A datetime without a time zone is read as UTC.
* The currency `SOL` returns no trades on the history server; SOL options are found under `USDC` as `SOL_USDC`.

## Contributing ##
If you find a bug or would like to suggest an enhancement, please create an issue or submit a pull request. We welcome any contributions or feedback to make this script more useful and user-friendly for the cryptocurrency community.
