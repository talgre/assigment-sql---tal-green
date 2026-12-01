import sys

from sqlalchemy import create_engine, func, select, update
from sqlalchemy.orm import Session

from orm import Album, Customer, Invoice, InvoiceItem, Track

engine = create_engine("sqlite:///chinook.db")


def get_canadian_invoices():
    """Return invoice dates and billing addresses for Canadian invoices from 2012-2013."""
    with Session(engine) as session:
        stmt = (
            select(Invoice.InvoiceDate, Invoice.BillingAddress)
            .where(
                Invoice.BillingCountry == "Canada",
                func.strftime("%Y", Invoice.InvoiceDate).between("2012", "2013"),
            )
            .order_by(Invoice.InvoiceDate)
        )
        return session.execute(stmt).all()


def get_most_loyal(limit: int = 10):
    """Return top customers ranked by total invoice spend."""
    with Session(engine) as session:
        total = func.sum(Invoice.Total).label("total")
        stmt = (
            select(
                Customer.FirstName,
                Customer.LastName,
                Customer.Email,
                total,
            )
            .join(Invoice, Customer.CustomerId == Invoice.CustomerId)
            .group_by(Customer.CustomerId)
            .order_by(total.desc())
            .limit(limit)
        )
        return session.execute(stmt).all()


def raise_popular_albums(min_sales: int = 10, factor: float = 1.05):
    """Increase unit price by 5% for tracks on albums with more than 10 sales."""
    with Session(engine) as session:
        # Step 1: IDs of popular albums (more than `min_sales` invoice lines)
        popular_album_ids = (
            select(Album.AlbumId)
            .join(Track, Track.AlbumId == Album.AlbumId)
            .join(InvoiceItem, InvoiceItem.TrackId == Track.TrackId)
            .group_by(Album.AlbumId)
            .having(func.count() > min_sales)
        )

        # Step 2: raise the price of every track on those albums
        stmt = (
            update(Track)
            .where(Track.AlbumId.in_(popular_album_ids))
            .values(UnitPrice=Track.UnitPrice * factor)
        )
        result = session.execute(stmt)

        # Step 3: save the changes
        session.commit()
        return result.rowcount


if __name__ == "__main__":
    invoices = get_canadian_invoices()
    print(f"Canadian invoices ({len(invoices)} rows):")
    for row in invoices:
        print(" ", row)

    print("\nMost loyal customers:")
    for row in get_most_loyal():
        print(" ", row)

    # The price update is saved permanently, so it only runs when asked:
    #   python queries.py --update
    if "--update" in sys.argv:
        print("\nUpdated tracks count:", raise_popular_albums())
    else:
        print("\nPrice update skipped. Run with --update to raise prices.")