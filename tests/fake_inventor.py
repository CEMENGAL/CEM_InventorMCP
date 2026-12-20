"""Cemengal: a fake Inventor COM tree for the tests: one open part with a 100 x 60 x 10 mm plate body.

Every property assignment and every call of a method that changes Inventor is written to a shared journal, so a
test can prove that a read changed nothing (docs/decisions/0003). Geometry is in centimetres, as Inventor's COM
API gives it.
"""


class Journal(list):
    def changes(self):
        return list(self)


class Fake:
    """A COM-like object: attributes from the constructor; any later assignment is journalled."""

    def __init__(self, journal, **attrs):
        object.__setattr__(self, "_journal", journal)
        for key, value in attrs.items():
            object.__setattr__(self, key, value)

    def __setattr__(self, key, value):
        self._journal.append(("set", type(self).__name__, key))
        object.__setattr__(self, key, value)

    def _change(self, name, *args):
        self._journal.append(("call", type(self).__name__, name))


class Collection(Fake):
    """A 1-based COM collection."""

    def __init__(self, journal, items=(), **attrs):
        super().__init__(journal, _items=list(items), **attrs)

    @property
    def Count(self):
        return len(self._items)

    def Item(self, index):
        if not 1 <= index <= len(self._items):
            raise IndexError(index)
        return self._items[index - 1]


class Point(Fake):
    pass


class Vertex(Fake):
    pass


def vertex(journal, x, y, z):
    return Vertex(journal, Point=Point(journal, X=x, Y=y, Z=z))


class Edge(Fake):
    pass


class Face(Fake):
    pass


class Body(Fake):
    pass


class Feature(Fake):
    def Delete(self):
        self._change("Delete")


class Parameter(Fake):
    pass


class Sketch(Fake):
    pass


class Features(Collection):
    pass


class Sketches(Collection):
    def Add(self, plane):
        self._change("Add")
        sketch = Sketch(self._journal, Name=f"Sketch{len(self._items) + 1}")
        self._items.append(sketch)
        return sketch


class Parameters(Collection):
    pass


class ComponentDefinition(Fake):
    pass


class Document(Fake):
    def Save(self):
        self._change("Save")

    def SaveAs(self, path, save_copy_as):
        self._change("SaveAs", path, save_copy_as)
        self.saved_as = (path, save_copy_as)

    def Update(self):
        self._change("Update")

    def Close(self, skip_save=False):
        self._change("Close")


class Application(Fake):
    pass


def plate(journal):
    """The body of a 100 x 60 x 10 mm plate centred on the origin (cm): 6 faces, 12 edges, 8 vertices."""
    xs, ys, zs = (-5.0, 5.0), (-3.0, 3.0), (0.0, 1.0)
    v = {(i, j, k): vertex(journal, xs[i], ys[j], zs[k]) for i in (0, 1) for j in (0, 1) for k in (0, 1)}
    edges = []
    for (a, b) in [((0, 0, 0), (1, 0, 0)), ((0, 1, 0), (1, 1, 0)), ((0, 0, 1), (1, 0, 1)), ((0, 1, 1), (1, 1, 1)),
                   ((0, 0, 0), (0, 1, 0)), ((1, 0, 0), (1, 1, 0)), ((0, 0, 1), (0, 1, 1)), ((1, 0, 1), (1, 1, 1)),
                   ((0, 0, 0), (0, 0, 1)), ((1, 0, 0), (1, 0, 1)), ((0, 1, 0), (0, 1, 1)), ((1, 1, 0), (1, 1, 1))]:
        edges.append(Edge(journal, StartVertex=v[a], StopVertex=v[b]))

    def face(keys, area):
        verts = [v[k] for k in keys]
        own = [e for e in edges if e.StartVertex in verts and e.StopVertex in verts]
        return Face(journal, SurfaceType=5890, Vertices=Collection(journal, verts),
                    Edges=Collection(journal, own), Evaluator=Fake(journal, Area=area))

    corners = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    faces = [face([c for c in corners if c[2] == 1], 60.0), face([c for c in corners if c[2] == 0], 60.0),
             face([c for c in corners if c[0] == 0], 6.0), face([c for c in corners if c[0] == 1], 6.0),
             face([c for c in corners if c[1] == 0], 10.0), face([c for c in corners if c[1] == 1], 10.0)]
    box = Fake(journal, MinPoint=Point(journal, X=-5.0, Y=-3.0, Z=0.0), MaxPoint=Point(journal, X=5.0, Y=3.0, Z=1.0))
    return Body(journal, Faces=Collection(journal, faces), Edges=Collection(journal, edges), RangeBox=box)


def part_app(journal=None):
    """(app, doc, journal): Inventor 2024 with one unsaved part holding the plate, an extrusion and a hole."""
    journal = journal if journal is not None else Journal()
    params = Parameters(journal, [
        Parameter(journal, Name="d0", Value=1.0, Expression="10 mm", Units="mm"),
        Parameter(journal, Name="d1", Value=0.8, Expression="8 mm", Units="mm"),
    ])
    params.UserParameters = Parameters(journal, [])  # set before the journal matters
    comp = ComponentDefinition(
        journal,
        SurfaceBodies=Collection(journal, [plate(journal)]),
        MassProperties=Fake(journal, Volume=60.0),  # cm3 = 60,000 mm3
        Features=Features(journal, [Feature(journal, Name="Extrusion1", Type=83886592, Suppressed=False),
                                    Feature(journal, Name="Hole1", Type=83907072, Suppressed=False)]),
        Sketches=Sketches(journal, [Sketch(journal, Name="Sketch1"), Sketch(journal, Name="Sketch2")]),
        Parameters=params,
        WorkPlanes=Collection(journal, [Fake(journal, Name=n) for n in ("YZ", "XZ", "XY")]),
        WorkAxes=Collection(journal, [Fake(journal, Name=n) for n in ("X", "Y", "Z")]),
    )
    doc = Document(journal, DisplayName="Pieza1", FullFileName="", DocumentType=12290, ComponentDefinition=comp,
                   Dirty=True)
    app = Application(journal, ActiveDocument=doc, SoftwareVersion=Fake(journal, DisplayVersion="2024.3"),
                      Documents=Collection(journal, [doc]))
    journal.clear()
    return app, doc, journal


# --- an Inventor that also models -----------------------------------------------------------------------------------

class Made(Fake):
    """What Inventor hands out while it models: any member asked of it exists. Its label says how it was made, so the
    journal holds the geometry and the order Inventor received."""

    def __init__(self, journal, label, **attrs):
        super().__init__(journal, _label=label, **attrs)

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        child = Made(self._journal, f"{self._label}.{name}")
        object.__setattr__(self, name, child)
        return child

    def __setattr__(self, key, value):
        self._journal.append(("set", f"{self._label}.{key}", said(value)))
        object.__setattr__(self, key, value)

    def __call__(self, *args):
        given = [said(a) for a in args]
        self._journal.append(("call", self._label, *given))
        return Made(self._journal, f"{self._label}({', '.join(str(g) for g in given)})")


def said(value):
    """A call's argument as the journal keeps it: plain data as it is, an object by its label."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    return getattr(value, "_label", None) or getattr(value, "Name", None) or type(value).__name__


class Gathered(Made):
    """An EdgeCollection or an ObjectCollection."""

    def __init__(self, journal, label):
        super().__init__(journal, label, Count=0)

    def Add(self, item):
        self._journal.append(("call", f"{self._label}.Add", said(item)))
        object.__setattr__(self, "Count", self.Count + 1)


class TransientObjects(Made):
    def CreateEdgeCollection(self):
        return Gathered(self._journal, "EdgeCollection")

    def CreateObjectCollection(self):
        return Gathered(self._journal, "ObjectCollection")


class FeatureBuilder(Made):
    """comp.Features.<Kind>Features: Add... makes a feature and changes the volume; a hole cuts only towards -Z."""

    def __init__(self, journal, kind, comp):
        super().__init__(journal, f"{kind}Features", _kind=kind, _comp=comp)

    def __getattr__(self, name):
        if not name.startswith("Add"):
            return super().__getattr__(name)

        def add(*args):
            self._journal.append(("call", f"{self._label}.{name}", *[said(a) for a in args]))
            features, mass = self._comp.Features, self._comp.MassProperties
            change = {"Hole": -0.5 if 20994 in args else 0.0, "Cut": -0.25, "Fillet": -0.1, "Chamfer": -0.1}.get(self._kind, 12.5)
            object.__setattr__(mass, "Volume", mass.Volume + change)
            label = f"{self._kind}{len(features._items) + 1}"
            made = Made(self._journal, label, Name=label, Type=83886592, Suppressed=False)
            features._items.append(made)
            return made

        return add


class ModelFeatures(Features):
    def __getattr__(self, name):
        if not name.endswith("Features"):
            raise AttributeError(name)
        return FeatureBuilder(self._journal, name.removesuffix("Features"), self._comp)


class ModelSketches(Sketches):
    def Add(self, plane):
        self._journal.append(("call", "Sketches.Add", said(plane)))
        label = f"Sketch{len(self._items) + 1}"
        sketch = Made(self._journal, label, Name=label)
        self._items.append(sketch)
        return sketch


class WorkPlanes(Collection):
    def AddByPlaneAndOffset(self, plane, offset):
        self._journal.append(("call", "WorkPlanes.AddByPlaneAndOffset", said(plane), offset))
        return Made(self._journal, f"{said(plane)}{offset:+g}cm")


class Documents(Collection):
    def Add(self, kind, template, visible):
        self._journal.append(("call", "Documents.Add", kind, template, visible))
        return Made(self._journal, "Document", DisplayName="Pieza2")


def modelling_app(templates="", journal=None):
    """(app, doc, journal): part_app's Inventor, which also takes every sketch, feature, parameter and document tool."""
    app, doc, journal = part_app(journal)
    comp = doc.ComponentDefinition
    put = object.__setattr__
    put(comp, "Features", ModelFeatures(journal, comp.Features._items, _comp=comp))
    sketches = [Made(journal, s.Name, Name=s.Name) for s in comp.Sketches._items]
    put(comp, "Sketches", ModelSketches(journal, sketches))
    put(comp, "WorkPlanes", WorkPlanes(journal, comp.WorkPlanes._items))
    put(comp, "ActiveSheetMetalStyle", Made(journal, "SheetMetalStyle", Name="Default_mm", Thickness="0.8 mm"))
    put(comp.Parameters, "UserParameters", Made(journal, "UserParameters"))
    put(app, "Documents", Documents(journal, [doc]))
    put(app, "TransientGeometry", Made(journal, "TG"))
    put(app, "TransientObjects", TransientObjects(journal, "TransientObjects"))
    put(app, "TransactionManager", Made(journal, "TransactionManager"))
    put(app, "FileLocations", Fake(journal, TemplatesPath=str(templates)))
    put(app, "ApplicationAddIns", Collection(journal, [
        Made(journal, f"{kind} translator", DisplayName=f"Autodesk Inventor {kind} Translator") for kind in ("STEP", "STL", "SAT", "IGES")]))
    return app, doc, journal
