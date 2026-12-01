"""
Runs the three original SQL queries from the ORM classwork with Python's
built-in sqlite3 module. Use the output as the "answer key" to compare
against your SQLAlchemy code in queries.py.

Usage:
    python sqlite_check.py            # runs all 3; query 3 is ROLLED BACK (DB unchanged)
    python sqlite_check.py --commit   # runs all 3 and SAVES the price update to the DB
"""

import sqlite3
import sys

DB_PATH = "chinook.db"


# ---------------------------------------------------------------------------
# Query 1: invoice details for purchases during 2012-13 from Canada
# ---------------------------------------------------------------------------
def canada_invoices_2012_2013(cur):
    cur.execute("""
        select InvoiceDate, BillingAddress
        from invoices
        where strftime('%Y', InvoiceDate) between '2012' and '2013'
          and BillingCountry = 'Canada';
    """)
    return cur.fetchall()


# ---------------------------------------------------------------------------
# Query 2: our 10 most loyal customers (highest total spent)
# ---------------------------------------------------------------------------
def most_loyal_customers(cur):
    cur.execute("""
        select c.FirstName, c.LastName, c.Email, sum(i.Total) as total
        from customers c
        join invoices i on c.CustomerId = i.CustomerId
        group by c.CustomerId
        order by total desc
        limit 10;
    """)
    return cur.fetchall()


# ---------------------------------------------------------------------------
# Query 3: raise prices by 5% for tracks on popular albums
#          (albums with more than 10 invoice line items)
# ---------------------------------------------------------------------------
POPULAR_ALBUMS_SQL = """
    select a.AlbumId
    from albums a
    join tracks t on a.AlbumId = t.AlbumId
    join invoice_items i on t.TrackId = i.TrackId
    group by a.AlbumId
    having count(*) > 10
"""


def popular_track_prices(cur):
    """Helper: current prices of tracks on popular albums (to see before/after)."""
    cur.execute(f"""
        select TrackId, AlbumId, UnitPrice
        from tracks
        where AlbumId in ({POPULAR_ALBUMS_SQL})
        order by TrackId;
    """)
    return cur.fetchall()


def raise_popular_album_prices(cur):
    # sqlite3 only auto-starts a transaction for statements beginning with
    # UPDATE/INSERT/DELETE. This one begins with WITH, so start it explicitly,
    # otherwise the change is saved immediately and rollback() can't undo it.
    changes_before = cur.connection.total_changes
    cur.execute("begin")
    cur.execute(f"""
        with popular as ({POPULAR_ALBUMS_SQL})
        update tracks
        set UnitPrice = UnitPrice * 1.05
        where AlbumId in popular;
    """)
    return cur.connection.total_changes - changes_before  # number of tracks updated


# ---------------------------------------------------------------------------
def print_rows(title, rows, limit=None):
    print(f"\n=== {title} ({len(rows)} rows) ===")
    for row in rows[:limit] if limit else rows:
        print(row)
    if limit and len(rows) > limit:
        print(f"... ({len(rows) - limit} more)")


def main():
    save_changes = "--commit" in sys.argv

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()

    try:
        print_rows("Query 1: Canada invoices 2012-2013", canada_invoices_2012_2013(cur))
        print_rows("Query 2: Most loyal customers", most_loyal_customers(cur))

        before = popular_track_prices(cur)
        updated = raise_popular_album_prices(cur)
        after = popular_track_prices(cur)

        print(f"\n=== Query 3: Raise popular album prices ===")
        print(f"Tracks updated: {updated}")
        print("First 5 tracks before -> after:")
        for b, a in list(zip(before, after))[:5]:
            print(f"  TrackId {b[0]}: {b[2]} -> {round(a[2], 4)}")

        if save_changes:
            con.commit()
            print("\nChanges COMMITTED to the database.")
        else:
            con.rollback()
            print("\nChanges ROLLED BACK (database unchanged). Use --commit to save.")
    finally:
        con.close()


if __name__ == "__main__":
    main()
