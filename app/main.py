from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from geoalchemy2 import WKTElement
from geoalchemy2.shape import to_shape
from pydantic import BaseModel
from pyproj import CRS, Transformer
from shapely.geometry import Point
from shapely.ops import transform
from sqlalchemy.orm import Session

from .database import SessionLocal, engine
from .models import Base, Bnd, Grn


METERS2YARDS = 1.093613

Base.metadata.create_all(bind=engine)

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8013",
        "https://bandoncaddy.org",
        "https://www.bandoncaddy.org",
    ],  # explicit origins required with credentials
    allow_credentials=True,
    allow_methods=["GET"],
    allow_headers=["Authorization", "Content-Type"],
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class Response(BaseModel):
    course: str = "None"
    hole: int = 19
    front: int = 0
    center: int = 0
    back: int = 0
    on_site: bool
    par: int
    yards: int
    sq_ft: int


def transform_to_UTM(lon: float, lat: float) -> Point:
    wgs84 = CRS("EPSG:4326")
    utm = CRS("EPSG:26910")
    project = Transformer.from_crs(wgs84, utm, always_xy=True).transform
    pt = Point(lon, lat)
    return transform(project, pt)


def get_bounds(db: Session, point: Point):
    rec = db.query(Bnd).filter(  # both lines below work!!
        # func.ST_Contains(Bnd.geometry, WKTElement(point.wkt))
        Bnd.geometry.ST_Intersects(WKTElement(point.wkt))
    )
    print(str(rec))  # this is the way to get the SQL!!!
    # print(f"{rec.count()=}")
    return rec.first(), bool(rec.count())


def get_record(t: tuple, db: Session):
    course, green = t
    return (
        db.query(Grn).filter(Grn.course == course).filter(Grn.green_no == green).first()
    )


@app.get("/measure", response_model=Response)
def read_distances(
    track: str = "",
    green: int = 1,
    lat=43.17419835396825,
    lon=-124.38951194528615,  # 15 fairway
    db: Session = Depends(get_db),
):
    if green not in range(1, 20):  # use 19 for lower green on pac 9
        return Response()
    point = transform_to_UTM(lon, lat)  # print(f"{point.wkt=}")
    bounds, on_site = get_bounds(db, point)
    if track:
        rec = get_record((track, green), db)
    elif not on_site:
        rec = get_record(("bandon", 1), db)
    else:
        rec = get_record((bounds.course, bounds.green_no), db)
    polygon = to_shape(rec.geometry)
    print(f"{on_site=}")
    return Response(
        course=rec.course,
        hole=rec.green_no,
        front=int(point.distance(polygon) * METERS2YARDS),
        center=int(point.distance(polygon.centroid) * METERS2YARDS),
        back=int(point.hausdorff_distance(polygon) * METERS2YARDS),
        on_site=on_site,
        par=rec.par,
        sq_ft=rec.sq_ft,
        yards=rec.yards,
    )


"""
lat = 43.17419835396825,
lon = -124.38951194528615, # 15 fairway
lat = 43.17594092,
lon = -124.38642774, # 13th green of trails
lat = 43.17637634579635,
lon = -124.37251592314665,  # home
lat = 43.18647178212453,
lon = -124.39929791179547,  # 16 bandon fairway
lat = 43.187306,
lon = -124.398222, # 15 bandon tee
lat = 43.188167,
lon = -124.390528, # 1st starter shack corner
lat = 43.191472,
lon = -124.390361, # 2nd tee
lat = 43.1847296,
lon = -124.3923103, # 1st tee of trails
lat = 43.181944,
lon = -124.393064, # 1st green of trails
"""
