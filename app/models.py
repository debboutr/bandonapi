from sqlalchemy import Column, Integer, String
from geoalchemy2 import Geometry

from .database import Base


class Grn(Base):
    __tablename__ = "greens"
    ogc_fid = Column(Integer, primary_key=True, index=True)
    green_no = Column(Integer)
    par = Column(Integer)
    sq_ft = Column(Integer)
    yards = Column(Integer)
    course = Column(String(10))
    geometry = Column(Geometry("POLYGON"))


class Bnd(Base):
    __tablename__ = "bounds"
    ogc_fid = Column(Integer, primary_key=True, index=True)
    green_no = Column(Integer)
    course = Column(String(10))
    geometry = Column(Geometry("POLYGON"))
