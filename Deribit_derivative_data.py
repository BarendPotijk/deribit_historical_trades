import time
import requests
import pandas as pd
from datetime import datetime as dt
from datetime import date, timedelta, timezone

URL = 'https://history.deribit.com/api/v2/public/get_last_trades_by_currency_and_time'
EPOCH = dt(1970, 1, 1, tzinfo=timezone.utc)
RATE_LIMIT_CODE = 10028  # Deribit's "too_many_requests" error
MAX_ATTEMPTS = 5         # tries per page before giving up on a rate-limited request

# Time-related functions. Everything is UTC, because that is what Deribit's timestamps are.
def datetime_to_timestamp(moment, end_of_day: bool = False) -> int:
    """Converts a date or datetime object to a Unix timestamp in milliseconds (UTC).

    A plain date becomes the first millisecond of that UTC day, or the last one when
    end_of_day is True. A datetime is used as the exact instant; without tzinfo it is read as UTC.
    """
    if isinstance(moment, dt):
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=timezone.utc)
    else:
        moment = dt.combine(moment, dt.max.time() if end_of_day else dt.min.time(), tzinfo=timezone.utc)
    # Integer division of timedeltas keeps this exact; going through a float can round 23:59:59.999999 up into the next day.
    return (moment - EPOCH) // timedelta(milliseconds=1)

def timestamp_to_datetime(timestamp):
    """Converts a Unix timestamp in milliseconds to a (naive) UTC datetime object."""
    return (EPOCH + timedelta(milliseconds=timestamp)).replace(tzinfo=None)

def request_page(session, params) -> dict:
    """Requests one page of trades and returns the "result" part of the response.

    A rate-limit reply is retried with an increasing pause. Any other problem raises an
    error that carries Deribit's own message.
    """
    for attempt in range(MAX_ATTEMPTS):
        if attempt > 0:
            time.sleep(2 ** (attempt - 1))  # wait 1, 2, 4, 8 seconds before the 2nd to 5th try
        response = session.get(URL, params=params, timeout=30)
        try:
            response_data = response.json()
        except ValueError:  # the body is not JSON, e.g. a proxy or gateway error page
            response_data = {}
        error = response_data.get("error")
        if response.status_code == 429 or (error and error.get("code") == RATE_LIMIT_CODE):
            continue
        if error:
            raise RuntimeError(f"Deribit API error: {error}")
        response.raise_for_status()
        return response_data["result"]
    raise RuntimeError(f"Deribit kept rate-limiting the request after {MAX_ATTEMPTS} attempts")

def fetch_trades(currency: str, kind: str, start_timestamp: int, end_timestamp: int, count: int = 10000) -> list:
    """Returns every trade between two millisecond timestamps (both inclusive), oldest first.

    The API returns at most `count` trades per request, so the window is walked page by page.
    """
    params = {
        "currency": currency,
        "kind": kind,
        "count": count,
        "include_old": True,
        "sorting": "asc",  # oldest first. The API's default is newest first, which cannot be paged forward.
        "start_timestamp": start_timestamp,
        "end_timestamp": end_timestamp
    }
    trades = []
    seen_trade_ids = set()

    # Use a session object to make requests to the API endpoint in a loop, paging through results until all data has been retrieved
    with requests.Session() as session:
        while True:
            result = request_page(session, params)
            page = result["trades"]
            for trade in page:
                if trade["trade_id"] not in seen_trade_ids:
                    seen_trade_ids.add(trade["trade_id"])
                    trades.append(trade)
            if len(page) == 0 or not result["has_more"]:
                break
            # Continue from the last timestamp itself rather than one millisecond later: several trades can share
            # a millisecond, and a page may end halfway through such a group. The ones already collected come back
            # again and are skipped through seen_trade_ids.
            last_timestamp = page[-1]["timestamp"]
            if last_timestamp > params["start_timestamp"]:
                params["start_timestamp"] = last_timestamp
            else:
                # A whole page within one millisecond: step past it, otherwise the same page would repeat forever.
                params["start_timestamp"] = last_timestamp + 1
    return trades

def derivative_data(currency: str, kind: str, start_date: date, end_date: date, count: int = 10000) -> pd.DataFrame:
    """Returns derivative trade data for a specified currency and time range.

    Args:
        currency (str): The currency symbol, e.g. 'BTC'.
        kind (str): The type of derivative: 'option', 'future', 'future_combo', 'option_combo', 'combo' or 'any'.
        start_date (date): The start of the time range (inclusive). A date means 00:00 UTC on that day;
            a datetime is used as the exact instant (read as UTC when it has no tzinfo).
        end_date (date): The end of the time range (inclusive). A date means the whole of that UTC day;
            a datetime is used as the exact instant.
        count (int, optional): The maximum number of trades to retrieve per request. Defaults to 10000.

    Returns:
        pandas.DataFrame: A dataframe of derivative trade data for the specified currency and time range,
            oldest trade first, with the trade time in UTC in the column date_time. Empty if there are no trades.
    """

    # Validate input arguments
    assert isinstance(currency, str), "currency must be a string"
    assert isinstance(kind, str), "kind must be a string"
    assert isinstance(start_date, date), "start_date must be a date or datetime object"
    assert isinstance(end_date, date), "end_date must be a date or datetime object"
    start_timestamp = datetime_to_timestamp(start_date)
    end_timestamp = datetime_to_timestamp(end_date, end_of_day=True)
    assert start_timestamp <= end_timestamp, "start_date must be before or equal to end_date"

    derivative_list = fetch_trades(currency, kind, start_timestamp, end_timestamp, count)

    # Create a pandas dataframe from the derivative trade data
    derivative_data = pd.DataFrame(derivative_list)
    if len(derivative_data) == 0:
        return derivative_data
    derivative_data["date_time"] = pd.to_datetime(derivative_data["timestamp"], unit='ms')
    return derivative_data

if __name__ == "__main__":
    # Example: all BTC option trades of yesterday (UTC)
    yesterday = dt.now(timezone.utc).date() - timedelta(days=1)
    example = derivative_data("BTC", "option", yesterday, yesterday)
    print(f"{len(example)} BTC option trades on {yesterday} (UTC)")
    print(example.head())
