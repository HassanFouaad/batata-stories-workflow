"""Runs inside Blender: builds the people, poses them, closes their hands, drops their clothes, renders the layers.

  blender -b --factory-startup -P tools/rig.py -- JOB.json

studio.py writes JOB.json from a cast, a take and the library. Lengths are metres for a body whose hips are 0.94 m up,
and every pose is scaled to the person who plays it. People face -Y. +X is their left. Frames count from 0 in each take.
"""
import json, math, os, subprocess, sys, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))      # Blender doesn't look beside the script by itself
import bpy                                                         # first: it brings the other Blender modules with it
import addon_utils
import numpy as np
from mathutils import Matrix, Quaternion, Vector as V
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

REGIONS = "skin face lips nail white iris lash linen sash hair wood metal stone clay paper cloth_a cloth_b leather floor wall".split() + [f"own{i}" for i in range(1, 9)] + ["painted", "leaf", "glass", "gold", "rope", "grain", "strand"]
INDEX = {name: i + 1 for i, name in enumerate(REGIONS)}
HIPS = .94                                                         # the body every pose in the library is written for
BONES = {"arm": (("upperarm01", "upperarm02"), ("lowerarm01", "lowerarm02"), "wrist"), "leg": (("upperleg01", "upperleg02"), ("lowerleg01", "lowerleg02"), "foot")}
CURLS = {"rest": (12, 22, 12), "open": (0, 4, 2), "flat": (0, 0, 0), "fist": (78, 98, 62), "point": (72, 92, 55), "pinch": (45, 48, 20), "cup": (28, 34, 18)}
FACE = {"brow_down": ("eyebrows-left-down", "eyebrows-right-down"), "brow_up": ("eyebrows-left-up", "eyebrows-right-up"), "worry": ("eyebrows-left-inner-up", "eyebrows-right-inner-up"),
        "squint": ("eye-left-slit", "eye-right-slit"), "wide": ("eye-left-opened-up", "eye-right-opened-up"), "shut": ("eye-left-closure", "eye-right-closure"),
        "open": ("mouth-open",), "smile": ("mouth-corner-puller",), "sad": ("mouth-depression",), "press": ("mouth-compression",), "pout": ("mouth-protusion",), "flare": ("nose-left-dilatation", "nose-right-dilatation")}
LIDS = {"eyeLookDownLeft", "eyeLookDownRight", "eyeLookUpLeft", "eyeLookUpRight"}      # from the pack of face units (fetch.py get face_units). Any other unit in it can be named in a pose as well


# ------------------------------------------------------------------ the human generator

def mpfb():
    """MPFB lives in whichever extension repository it was installed to."""
    for repo in ("blender_org", "user_default", "system"):
        name = f"bl_ext.{repo}.mpfb"
        try:
            if addon_utils.enable(name, default_set=True, persistent=True): break
        except Exception: continue
    if name not in sys.modules: sys.exit("MPFB isn't installed in this Blender. See direction/drawing.md, Set up")
    get = lambda s, c: getattr(__import__(f"{name}.services.{s}", fromlist=[c]), c)
    return {"human": get("humanservice", "HumanService"), "target": get("targetservice", "TargetService"), "asset": get("assetservice", "AssetService"), "packs": get("locationservice", "LocationService").get_user_data(),
            "targets": os.path.join(os.path.dirname(sys.modules[name].__file__), "data", "targets"), "version": ".".join(map(str, sys.modules[name].VERSION))}

KEYS = []                                                          # frames that get painted. Every material reports where its spot was in each of them

def region(name, cut=None, art=None, relief=0):
    """A material that only says which part of the drawing this is. cut is a picture whose transparent parts are left out, for strands of hair. art is a drawing on the surface, and relief carves it that deep."""
    key = f"{name}:{cut.name}" if cut else f"{name}:{os.path.basename(art)}:{relief}" if art else name; m = bpy.data.materials.get(key)
    if m: return m
    m = bpy.data.materials.new(key); m.pass_index = INDEX[name]
    if not m.node_tree: m.use_nodes = True                         # older Blenders start a material without nodes
    t = m.node_tree; t.nodes.clear()
    out, d = t.nodes.new("ShaderNodeOutputMaterial"), t.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs["Color"].default_value = (1, 1, 1, 1)
    if cut:
        pic, step, clear, either = (t.nodes.new(f"ShaderNode{n}") for n in ("TexImage", "Math", "BsdfTransparent", "MixShader")); pic.image = cut; step.operation = "GREATER_THAN"; step.inputs[1].default_value = .4
        for a, b in ((pic.outputs["Alpha"], step.inputs[0]), (step.outputs[0], either.inputs[0]), (clear.outputs[0], either.inputs[1]), (d.outputs[0], either.inputs[2]), (either.outputs[0], out.inputs[0])): t.links.new(a, b)
    else: t.links.new(d.outputs[0], out.inputs[0])
    for i in range(len(KEYS)): a, o = t.nodes.new("ShaderNodeAttribute"), t.nodes.new("ShaderNodeOutputAOV"); a.attribute_name = f"key{i}"; o.aov_name = f"key{i}"; t.links.new(a.outputs["Color"], o.inputs["Color"])
    if art:
        pic = t.nodes.new("ShaderNodeTexImage"); pic.image = bpy.data.images.load(art, check_existing=True); pic.interpolation = "Cubic"; t.links.new(pic.outputs["Color"], d.inputs["Color"])
        if relief: b = t.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value = 1; b.inputs["Distance"].default_value = relief; t.links.new(pic.outputs["Color"], b.inputs["Height"]); t.links.new(b.outputs["Normal"], d.inputs["Normal"])
    return m

def flesh(who, name, photo):
    """One person's skin: small folds, creases and pores in the surface itself, so light has something to catch on. photo is one of the generator's free skins. Only the small things in it are used, never its colour."""
    m = region(name, art=photo).copy(); m.name = f"{name}@{who}"; t = m.node_tree; d = next(n for n in t.nodes if n.type == "BSDF_DIFFUSE"); home = t.nodes.new("ShaderNodeAttribute"); home.attribute_name = "home"; last = None
    def bump(kind, height, deep):
        nonlocal last
        b = t.nodes.new("ShaderNodeBump"); b.name = kind; b.inputs["Strength"].default_value = 0; b.inputs["Distance"].default_value = deep; t.links.new(height, b.inputs["Height"])
        if last: t.links.new(last.outputs["Normal"], b.inputs["Normal"])
        last = b
    fold = t.nodes.new("ShaderNodeTexNoise"); fold.inputs["Scale"].default_value = 120; fold.inputs["Detail"].default_value = 4; fold.inputs["Roughness"].default_value = .62; t.links.new(home.outputs["Vector"], fold.inputs["Vector"]); bump("folds", fold.outputs[0], .00030)
    pore = t.nodes.new("ShaderNodeTexVoronoi"); pore.inputs["Scale"].default_value = 620; t.links.new(home.outputs["Vector"], pore.inputs["Vector"]); bump("pores", pore.outputs["Distance"], .00016)
    if photo: bump("photo", next(n for n in t.nodes if n.type == "TEX_IMAGE").outputs["Color"], .0008)
    t.links.new(last.outputs["Normal"], d.inputs["Normal"]); return m

def closeness(who, px):
    """How much of that relief shows. px is how many metres one pixel covers: anything finer than a pixel would only be noise."""
    for m in who.body.data.materials:
        for n in m.node_tree.nodes:
            if n.type == "BUMP": n.inputs["Strength"].default_value = min(1, max(0, 1.7 - px / {"folds": .0016, "pores": .00034, "photo": .0008}.get(n.name.split(".")[0], 1)))

def link(o): bpy.context.scene.collection.objects.link(o); return o


# ------------------------------------------------------------------ geometry

def frame(x, n):
    x = x.normalized(); n = (n - x * n.dot(x)).normalized()
    return Matrix((x, n, x.cross(n))).transposed()

def facing(z, x=(1, 0, 0)):
    """A turn that puts an object's long axis along z and its front as near to x as it can. With neither, nothing turns."""
    z, x = V(z).normalized(), V(x); x = x - z * x.dot(z); x = x.normalized() if x.length > 1e-4 else z.orthogonal().normalized(); return Matrix((x, z.cross(x), z)).transposed()

def about(axis, degrees): return Matrix.Rotation(math.radians(degrees), 3, V(axis))
def twist(q, axis): return (2 * math.atan2(V((q.x, q.y, q.z)).dot(axis), q.w) + math.pi) % (2 * math.pi) - math.pi

class Person:
    """One body, its skeleton and its clothes. Poses are worked out here with plain geometry, then written to Blender."""

    def __init__(self, spec, tools):
        human, target, folder = tools["human"], tools["target"], tools["targets"]; self.tools, self.own, self.painted = tools, {}, {}
        self.id, self.spec, b = spec["id"], spec, spec.get("body", {})
        macro = target.get_default_macro_info_dict()
        macro.update({k: b[k] for k in ("gender", "age", "muscle", "weight", "height", "proportions", "cupsize", "firmness") if k in b})
        macro["race"] = {k: b.get("mix", {}).get(k, 0) for k in ("asian", "caucasian", "african")} if b.get("mix") else {"asian": .1, "caucasian": .5, "african": .4}
        self.body = human.create_human(macro_detail_dict=macro); self.body.name = self.id
        for name, value in spec.get("sliders", {}).items():
            pair = [name.replace("/", f"/{s}-", 1) for s in "lr"] if not os.path.exists(os.path.join(folder, name + ".target.gz")) else [name]
            for n in pair: target.load_target(self.body, os.path.join(folder, n + ".target.gz"), weight=value)
        self.arm = human.add_builtin_rig(self.body, "default"); self.arm.name = self.id + ".rig"
        mix = max(macro["race"], key=macro["race"].get)
        for names in FACE.values():
            for n in names: target.load_target(self.body, os.path.join(folder, "expression", "units", mix, n + ".target.gz"), weight=0.0, name="face:" + n)
        more = os.path.join(tools["packs"], "targets", "faceunits"); self.units = [n for n in sorted(LIDS | {n for k in spec.get("keys", []) for n in k.get("face", {})}) if os.path.isfile(os.path.join(more, n + ".target"))]
        for n in self.units: target.load_target(self.body, os.path.join(more, n + ".target"), weight=0.0, name="face:" + n)
        bones = self.arm.data.bones
        self.rest = {x.name: x.matrix_local.copy() for x in bones}; self.up = {x.name: x.parent.name if x.parent else None for x in bones}
        self.kids = {x.name: [c.name for c in x.children] for x in bones}; self.long = {x.name: x.length for x in bones}
        self.k = self.rhead("root").z / HIPS; self.base = Matrix.Translation(V((*spec.get("at", (0, 0)), 0))) @ Matrix.Rotation(math.radians(spec.get("facing", 0)), 4, "Z")
        me = self.body.data; self.groups = {g.index: g.name for g in self.body.vertex_groups}
        self.weights = [{self.groups[g.group]: g.weight for g in v.groups} for v in me.vertices]
        self.co = self._shape(); self._regions(); self.clear()
        self.hands = {s: self._hand(s) for s in "LR"}; self.grips = {}; self.clothes, self.headwear, self.coats, self.grown = [], [], [], []
        self.marks = self._marks(); head = self.co[[i for i in self.skin if self.co[i][2] > self.marks["eye.L"][2] and abs(self.co[i][0]) < .12]]; self.crown = V((0, (head[:, 1].max() + head[:, 1].min()) / 2, head[:, 2].max())); self.wide = float(np.ptp(head[:, 0][head[:, 2] > self.crown.z - .07])) / .150     # hats are made for a head 15 cm wide

    # ---- rest shape
    def _shape(self):
        me = self.body.data; n = len(me.vertices) * 3; keys = me.shape_keys.key_blocks
        base = np.empty(n, "f4"); keys[0].data.foreach_get("co", base); out = base.copy(); tmp = np.empty(n, "f4")
        for k in list(keys)[1:]:
            if k.value: k.data.foreach_get("co", tmp); out += (tmp - base) * k.value
        return out.reshape(-1, 3)

    def of(self, *names, over=.5): return [i for i, w in enumerate(self.weights) if any(w.get(n, 0) > over for n in names)]

    def _regions(self):
        me = self.body.data; me.materials.clear(); order = ["skin", "face", "lips", "nail", "white", "iris", "lash"]; me.attributes.new("home", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", self.co.ravel()); photo = self._photo() if self.tools.get("cinema") else None; self.balls = {}
        for r in order: me.materials.append(flesh(self.id, r, photo) if self.tools.get("cinema") and r in ("skin", "face", "lips") else region(r))
        head = {"head", "jaw", "neck03"} | {n for n in self.rest if n.split("0")[0] in ("levator", "oris", "risorius", "temporalis", "orbicularis", "oculi", "special")}
        heady = {i for i, w in enumerate(self.weights) if sum(w.get(n, 0) for n in head) > .5}
        sets = [("face", heady), ("lips", set(self.of("lips"))), ("nail", set(self.of("fingernails", "toenails"))),
                ("lash", self._upper_lash()), ("white", set(self.of("helper-l-eye", "helper-r-eye")))]
        for p in me.polygons:
            vs = p.vertices[:]; p.use_smooth = True; p.material_index = 0
            for name, s in sets:
                if all(v in s for v in vs): p.material_index = order.index(name)
        if self.spec.get("under"):                                 # a short loincloth, drawn on the body itself. Whatever the kilt does, he's dressed
            me.materials.append(region(self.spec["under"] if isinstance(self.spec["under"], str) else "linen")); order.append("under"); hip = self.rhead("root").z; low = {i for i, c in enumerate(self.co) if hip * .80 < c[2] < hip * 1.07 and abs(c[0]) < .24}
            for p in me.polygons:
                if p.material_index == 0 and all(v in low for v in p.vertices) and not any(sum(w for n, w in self.weights[v].items() if n.startswith(("upperarm", "lowerarm", "wrist", "finger", "meta"))) > .1 for v in p.vertices): p.material_index = order.index("under")
        for s in "lr":
            eye = set(self.of(f"helper-{s}-eye")); c = self.co[list(eye)]; mid = V((c.max(0) + c.min(0)) / 2); self.balls[s.upper()] = mid
            for p in me.polygons:
                if p.vertices[0] in eye and all(v in eye for v in p.vertices):
                    at = sum((V(self.co[v]) for v in p.vertices), V((0, 0, 0))) / len(p.vertices)
                    if (at - mid).normalized().y < -math.cos(math.radians(26)): p.material_index = order.index("iris")
        show = self.body.vertex_groups.new(name="show"); self.skin = self.of("body")
        show.add(self.skin + list(sets[3][1]) + list(sets[4][1]), 1.0, "REPLACE")
        for m in self.body.modifiers:
            if m.type == "MASK": m.vertex_group = "show"; m.show_render = m.show_viewport = True
        m = self.body.modifiers.new("round", "SUBSURF"); m.levels, m.render_levels = 0, 1          # smooth outlines in the picture, the plain mesh for touch

    def _upper_lash(self):
        """The generator has two rows of lashes. The lower one looks like make-up in a drawing, so it stays out."""
        rows = [self.of(f"helper-l-eyelashes-{i}", f"helper-r-eyelashes-{i}") for i in (1, 2)]; return set(max(rows, key=lambda r: self.co[r][:, 2].mean()))

    def _marks(self):
        """Where the face is, in the head's own space. ink.py draws brows, hairline and stubble from these."""
        mid = self.co[[i for i in self.skin if abs(self.co[i][0]) < .007 and self.co[i][1] < 0]]; lips = self.co[self.of("lips")]; ears = self.co[self.of("ears")]; ear = ears[ears[:, 0] > 0].mean(0)
        eye = self.rtail("eye.L"); nose = mid[(mid[:, 2] < eye.z - .008) & (mid[:, 2] > lips[:, 2].max())]; low = mid[(mid[:, 2] < lips[:, 2].min() - .008) & (mid[:, 2] > lips[:, 2].min() - .075)]
        out = {"eye.L": eye, "eye.R": self.rtail("eye.R"), "ear": ear, "mouth": lips.mean(0), "nose": nose[nose[:, 1].argmin()], "chin": low[low[:, 1].argmin()]}
        for s, sg in (("L", 1), ("R", -1)):
            out[f"brow1.{s}"] = self.rtail(f"oculi01.{s}") + V((0, -.004, .004)); out[f"brow2.{s}"] = self.rhead(f"oculi01.{s}") + V((0, -.004, .007)); out[f"brow3.{s}"] = self.rhead(f"oculi02.{s}") + V((.002 * sg, -.003, .008))
        return {n: [float(x) for x in p] for n, p in out.items()}

    def _photo(self):
        """The free photographed skin nearest to this person, when that pack is installed. A cast can name one with skin_photo."""
        if self.spec.get("skin_art"): return self.spec["skin_art"]      # painted for this very person
        b = self.spec.get("body", {}); mix = b.get("mix") or {"caucasian": 1}; age = b.get("age", .5); folder = os.path.join(self.tools["packs"], "skins"); want = self.spec.get("skin_photo") or f"{'old' if age > .82 else 'middleage' if age > .56 else 'young'}_{max(mix, key=mix.get)}_{'male' if b.get('gender', 1) > .5 else 'female'}"
        for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else ():
            if name.lower().startswith(want.lower()):
                pics = sorted((p for p in os.listdir(os.path.join(folder, name)) if p.lower().endswith((".png", ".jpg", ".jpeg"))), key=lambda p: "diffuse" not in p.lower())
                if pics: return os.path.join(folder, name, pics[0])
        return None

    def skull(self):
        """The outside of the head at rest: top, chin, nose, back and both sides. Enough to say where it is in a picture."""
        m, y, z, wide = self.marks, self.crown.y, (self.crown.z + self.marks["chin"][2]) / 2, .075 * self.wide; return [V((0, y, self.crown.z)), V((0, m["chin"][1], m["chin"][2] - .012)), V(m["nose"]), V((0, 2 * y - m["nose"][1], z)), V((wide, y, z)), V((-wide, y, z))]

    def measure(self):
        """Sizes taken from the finished body. The checker reads these, so nobody can type them in."""
        top, sole = self.co[self.skin][:, 2].max(), self.co[self.skin][:, 2].min(); d = lambda a, b: (V(a) - V(b)).length
        chin = self.marks["chin"][2] - .012; hand = d(self.rhead("wrist.L"), self.rhead("finger3-1.L")) + sum(self.long[f"finger3-{j}.L"] for j in (1, 2, 3))
        face = (top - .035) - chin; fore = d(self.rhead("lowerarm01.L"), self.rhead("wrist.L")); foot = np.ptp(self.co[[i for i in self.skin if self.co[i][2] < .06 and self.co[i][0] > 0]][:, 1])
        return {"child": self.spec.get("body", {}).get("age", .5) < .4, "height_cm": round(float(top - sole) * 100, 1), "heads_tall": round(float((top - sole) / (top - chin)), 2), "hand_to_face": round(float(hand / face), 2), "foot_to_forearm": round(float(foot / fore), 2)}

    # ---- skeleton
    def clear(self): self.pose = {n: m.copy() for n, m in self.rest.items()}; self.basis = {n: Matrix.Identity(4) for n in self.rest}; self.mood = {}
    def _free(self, n): p = self.up[n]; return self.pose[p] @ self.rest[p].inverted() @ self.rest[n] if p else self.rest[n].copy()
    def _follow(self, n):
        for c in self.kids[n]: self.pose[c] = self._free(c) @ self.basis[c]; self._follow(c)
    def set(self, n, m): self.basis[n] = self._free(n).inverted() @ m; self.pose[n] = m.copy(); self._follow(n)
    def head(self, n): return self.pose[n].translation.copy()
    def tail(self, n): return self.pose[n] @ V((0, self.long[n], 0))
    def rhead(self, n): return self.rest[n].translation.copy()
    def rtail(self, n): return self.rest[n] @ V((0, self.long[n], 0))
    def spun(self, n): return self.pose[n].to_3x3() @ self.rest[n].to_3x3().inverted()
    def turn(self, n, axis, degrees, pivot=None):
        p = pivot or self.head(n); self.set(n, Matrix.Translation(p) @ Matrix.Rotation(math.radians(degrees), 4, axis) @ Matrix.Translation(-p) @ self.pose[n])
    def place(self, n, at, rot): self.set(n, Matrix.Translation(at) @ rot.to_4x4() @ self.rest[n].to_3x3().to_4x4())

    def limb(self, kind, s, target, pole, end=None, solve_only=False):
        """Shoulder to wrist or hip to ankle, bending only the way the joint bends. pole is a direction for the elbow or knee."""
        upper, lower, last = BONES[kind]; upper, lower, last = [f"{n}.{s}" for n in upper], [f"{n}.{s}" for n in lower], f"{last}.{s}"
        s0, e0, w0 = self.rhead(upper[0]), self.rhead(lower[0]), self.rhead(last); a, b = (e0 - s0).length, (w0 - e0).length
        at = self.head(upper[0]); to = V(target) - at; d = min(max(to.length, abs(a - b) + 1e-4), (a + b) * .998); x = to.normalized(); t = at + x * d
        side = V(pole); side = side - x * side.dot(x); side = side.normalized() if side.length > 1e-4 else x.orthogonal().normalized()
        ca = (a * a + d * d - b * b) / (2 * a * d); e = at + x * a * ca + side * a * math.sqrt(max(0, 1 - ca * ca))
        n0, n1 = (e0 - s0).cross(w0 - e0), (e - at).cross(t - e); ru = frame(e - at, n1) @ frame(e0 - s0, n0).transposed(); rl = frame(t - e, n1) @ frame(w0 - e0, n0).transposed()
        ax = (t - e).normalized(); q = (end @ rl.transposed()).to_quaternion() if end is not None else Quaternion(); ang = twist(q, ax)
        strain = {"short": max(0, to.length - (a + b) * .998), "twist": math.degrees(ang), "bend": math.degrees((Quaternion(ax, -ang) @ q).angle) if end is not None else 0}
        strain["bend"] = min(strain["bend"], 360 - strain["bend"])
        if solve_only: return strain
        for n in upper: self.place(n, at + ru @ (self.rhead(n) - s0), ru)
        for n, part in zip(lower, (.12, .6)): self.place(n, e + rl @ (self.rhead(n) - e0), Matrix.Rotation(ang * part, 3, ax) @ rl)
        self.place(last, t, end if end is not None else rl)
        return strain

    def shrug(self, s, wrist):
        """The collarbone goes along with a reaching arm, sixteen degrees at most."""
        n = f"clavicle.{s}"; sh, base = self.head(f"upperarm01.{s}"), self.head(n); now = (sh - base).normalized()
        q = now.rotation_difference((now + (V(wrist) - sh).normalized() * .35).normalized())
        if q.angle > 1e-5: self.turn(n, q.axis, min(math.degrees(q.angle), 16))

    # ---- hands
    def _hand(self, s):
        w, k2, k3, k5 = (self.rhead(f"{n}.{s}") for n in ("wrist", "finger2-1", "finger3-1", "finger5-1")); along = (k3 - w).normalized()
        across = k2 - k5; across = (across - along * across.dot(along)).normalized(); palm = along.cross(across)
        if (self.rtail(f"finger3-3.{s}") - k3).dot(palm) < 0: palm = -palm
        fat = {}
        for f in range(1, 6):
            for j in (1, 2, 3):
                n = f"finger{f}-{j}.{s}"; idx = self.of(n, over=.6); a, b = np.array(self.rhead(n)), np.array(self.rtail(n)); u = (b - a) / np.linalg.norm(b - a); p = self.co[idx] - a
                fat[n] = float(np.median(np.linalg.norm(p - np.outer(p @ u, u), axis=1))) if idx else .007
        pad = w + (k3 - w) * .74 - across * .004; own = set(self.skin); mine = {i for i, x in enumerate(self.weights) if i in own and sum(v for n, v in x.items() if n.endswith("." + s) and n.startswith(("wrist", "meta", "finger"))) > .4}
        faces = [p.vertices[:] for p in self.body.data.polygons if all(v in mine for v in p.vertices)]
        hit = BVHTree.FromPolygons([V(c) for c in self.co], faces).ray_cast(pad, palm, .06)
        lean = Matrix.Rotation(math.radians(22 if along.cross(across).dot(palm) > 0 else -22), 3, palm) @ across
        return {"wrist": w, "along": along, "across": across, "palm": palm, "pad": pad, "depth": hit[3] if hit[0] else .016, "fat": fat, "lean": lean, "verts": sorted(mine), "digits": np.array([sum(v for n, v in self.weights[i].items() if n.startswith("finger")) > .5 for i in sorted(mine)])}

    def seat(self, s, centre, axis, facing, radius):
        """Where the wrist goes when the palm lies against a handle."""
        h = self.hands[s]; axis = axis.normalized(); facing = (facing - axis * facing.dot(axis)).normalized(); rot = frame(axis, facing) @ frame(h["lean"], h["palm"]).transposed()
        return centre - facing * (h["depth"] + radius - .002) - rot @ (h["pad"] - h["wrist"]), rot

    def _gap(self, bones, tree, fat):
        worst = 1.0
        for n in bones:
            a, b = self.head(n), self.tail(n)
            for t in (.3, .65, 1.0):
                p = a.lerp(b, t); at, nor, _, d = tree.find_nearest(p)
                if at is not None: worst = min(worst, (-d if (p - at).dot(nor) < 0 else d) - fat[n])
        return worst

    def close(self, s, tree, limit=(80, 100, 65), squash=.0015):
        """Bend every finger joint by joint until skin meets the object, then bring the thumb round to it."""
        h = self.hands[s]; palm = self.spun(f"wrist.{s}") @ h["palm"]
        for f in (2, 3, 4, 5):
            bones = [f"finger{f}-{j}.{s}" for j in (1, 2, 3)]; hinge = (self.tail(bones[0]) - self.head(bones[0])).normalized().cross(palm).normalized()
            for j, top in enumerate(limit):
                for _ in range(top // 3):
                    self.turn(bones[j], hinge, 3)
                    if self._gap(bones[j:], tree, h["fat"]) < -squash: self.turn(bones[j], hinge, -3); break
        self._thumb(s, tree, squash)
        return {n: self.basis[n].copy() for n in self.basis if n.endswith("." + s) and n.startswith("finger")}

    def _thumb(self, s, tree, squash):
        h = self.hands[s]; bones = [f"finger1-{j}.{s}" for j in (1, 2, 3)]; r = self.spun(f"wrist.{s}"); along, across, palm = r @ h["along"], r @ h["across"], r @ h["palm"]
        sign = 1 if along.cross(-across).dot(palm) < 0 else -1; tips = [self.head(f"finger{f}-3.{s}") for f in (2, 3)]; best = (1e9, None)
        for oppose in range(0, 81, 10):
            for swing in (-20, -5, 10, 25):
                for b1 in range(0, 61, 15):
                    for b2 in range(0, 76, 15):
                        for b in bones: self.basis[b] = Matrix.Identity(4)
                        self.pose[bones[0]] = self._free(bones[0]); self._follow(bones[0])
                        self.turn(bones[0], along, oppose * sign); self.turn(bones[0], palm, swing)
                        hinge = (self.tail(bones[1]) - self.head(bones[1])).normalized().cross(-across + palm * .2).normalized(); self.turn(bones[1], hinge, b1); self.turn(bones[2], hinge, b2)
                        gap = self._gap(bones, tree, h["fat"]) + squash; tip = self.tail(bones[2]); far = tree.find_nearest(tip)[3]
                        cost = max(0, -gap) * 200 + abs(far - h["fat"][bones[2]]) * 12 + min((tip - q).length for q in tips) * 3 + (oppose + abs(swing) + b1 + b2) * .0008
                        if cost < best[0]: best = (cost, [self.basis[b].copy() for b in bones])
        for b, m in zip(bones, best[1]): self.basis[b] = m
        self.pose[bones[0]] = self._free(bones[0]) @ self.basis[bones[0]]; self._follow(bones[0])

    def fingers(self, s, shape, amount=1.0):
        h = self.hands[s]; r = self.spun(f"wrist.{s}"); palm = r @ h["palm"]
        for i, f in enumerate((2, 3, 4, 5)):
            a = CURLS["flat" if shape == "point" and f == 2 else "rest" if shape == "pinch" and f > 3 else shape]; more = 1 + .22 * i if shape in ("rest", "cup") else 1
            bones = [f"finger{f}-{j}.{s}" for j in (1, 2, 3)]; hinge = (self.tail(bones[0]) - self.head(bones[0])).normalized().cross(palm).normalized()
            for b, x in zip(bones, a): self.turn(b, hinge, x * more * amount)
        if shape in ("fist", "point", "pinch"):
            along, across = r @ h["along"], r @ h["across"]; sign = 1 if along.cross(-across).dot(palm) < 0 else -1; t = [f"finger1-{j}.{s}" for j in (1, 2, 3)]
            self.turn(t[0], along, 38 * sign * amount); hinge = (self.tail(t[1]) - self.head(t[1])).normalized().cross(-across + palm * .3).normalized(); self.turn(t[1], hinge, 28 * amount); self.turn(t[2], hinge, 34 * amount)

    # ---- the whole body
    def wait(self, p):
        """Standing straight on the spot where the shot begins. Clothes go on here, away from everybody else."""
        self.clear(); r = p["root"]; k = self.k; self.place("root", self.base @ V((r["at"][0] * k, r["at"][1] * k, self.rhead("root").z)), self.base.to_3x3() @ about((0, 0, 1), r.get("turn", 0)))

    def strike(self, p, world):
        """Take one pose, already blended between keys, and put the body in it."""
        self.clear(); k = self.k; r = p["root"]; at = self.base @ (V(r["at"]) * k); spin = self.base.to_3x3() @ about((0, 0, 1), r.get("turn", 0)) @ about((1, 0, 0), r.get("lean", 0)) @ about((0, 1, 0), r.get("side", 0))
        self.place("root", at, spin); sp = p.get("spine", {}); st = self.spec.get("stoop", 0)
        for n, part in zip(("spine05", "spine04", "spine03", "spine02", "spine01"), (.12, .16, .2, .24, .28)):
            for axis, key, plus in (((1, 0, 0), "bend", st), ((0, 1, 0), "side", 0), ((0, 0, 1), "turn", 0)):
                a = (sp.get(key, 0) + plus) * part
                if a: self.turn(n, self.spun("root") @ V(axis), a)
        strain = {}
        for s in "LR":
            if s in p.get("feet", {}): strain["foot." + s] = self._foot(s, p["feet"][s], spin)
        for s in "LR":
            h = p.get("hands", {}).get(s)
            if h: strain["hand." + s] = self._reach(s, h, world, spin)
        hd = p.get("head", {})
        if hd.get("look") is not None: self._look(V(world.point(hd["look"], self)), hd.get("tilt", 0), hd.get("much", 1))
        if p.get("eyes") is not None:
            to = V(world.point(p["eyes"], self))
            for s in "LR":
                n = f"eye.{s}"; q = (self.spun(n) @ V((0, -1, 0))).rotation_difference((to - self.head(n)).normalized())
                if q.angle > 1e-4: self.turn(n, q.axis, min(math.degrees(q.angle), 26))
        self.mood = dict(p.get("face", {}))
        for s, side in (("L", "Left"), ("R", "Right")):              # the lids go with the eyes: down when he looks down, up when he looks up
            d = self.spun("head").inverted() @ (self.spun(f"eye.{s}") @ V((0, -1, 0))); pitch = math.degrees(math.atan2(d.z, -d.y)); self.mood[f"eyeLookDown{side}"] = max(self.mood.get(f"eyeLookDown{side}", 0), min(1, max(0, -pitch - 4) / 26)); self.mood[f"eyeLookUp{side}"] = max(self.mood.get(f"eyeLookUp{side}", 0), min(1, max(0, pitch - 4) / 26))
        return strain

    def _foot(self, s, f, spin):
        """at is the ball of the foot, on the ground. heel lifts it and the toes stay down. A negative heel lands heel first."""
        k = self.k; n = f"foot.{s}"; ankle = self.rhead(n); ball = sum((self.rhead(f"toe{t}-1.{s}") for t in range(1, 6)), V((0, 0, 0))) / 5; ball.z = 0; heel = V((ankle.x, ankle.y + .05 * k, 0)); a = f.get("heel", 0)
        yaw = self.base.to_3x3() @ about((0, 0, 1), f.get("turn", 0)); tip = yaw @ about((1, 0, 0), a); pivot = ball if a >= 0 else heel
        where = self.base @ V((f["at"][0] * k, f["at"][1] * k, f.get("lift", 0) * k)); on = where if a >= 0 else where + yaw @ (heel - ball)
        res = self.limb("leg", s, on + tip @ (ankle - pivot), spin @ V(f.get("knee", (.12 if s == "L" else -.12, -1, .15))), tip)
        if a > 0:
            for t in range(1, 6): self.turn(f"toe{t}-1.{s}", tip @ V((1, 0, 0)), -a * .92)
        return res

    def _reach(self, s, h, world, spin):
        k = self.k; pole = spin @ V(h.get("elbow", (.75 if s == "L" else -.75, .75, -.55)))
        if "hold" in h:
            wrist, rot = world.grip(self, s, h); self.shrug(s, wrist); res = self.limb("arm", s, wrist, pole, rot)
            for n, m in self.grips[(s, h["hold"])]["fingers"].items(): self.basis[n] = m
            self._follow(f"wrist.{s}")
            return res
        hd = self.hands[s]; palm = V(h.get("palm", (0, 0, -1))).normalized(); point = V(h.get("point", (0, -1, 0))); rot = self.base.to_3x3() @ frame(point, palm) @ frame(hd["along"], hd["palm"]).transposed()
        at = V(world.point(h["at"], self)); self.shrug(s, at); res = self.limb("arm", s, at - rot @ (hd["pad"] - hd["wrist"]) - rot @ hd["palm"] * (hd["depth"] if "on" in h else 0), pole, rot)
        self.fingers(s, h.get("shape", "rest"), h.get("curl", 1))
        return res

    def _look(self, point, tilt, much):
        for n, part in (("neck01", .22), ("neck03", .45), ("head", 1.0)):
            eye = (self.head("eye.L") + self.head("eye.R")) / 2; q = (self.spun("head") @ V((0, -1, 0))).rotation_difference((point - eye).normalized())
            if q.angle > 1e-4: self.turn(n, q.axis, min(math.degrees(q.angle), 62) * part * much)
        r = self.spun("head"); fwd, up = r @ V((0, -1, 0)), r @ V((0, 0, 1)); level = (self.spun("spine01") @ V((0, 0, 1))).lerp(V((0, 0, 1)), .6); level = (level - fwd * level.dot(fwd)).normalized()
        self.turn("head", fwd, math.degrees(math.atan2(up.cross(level).dot(fwd), up.dot(level))) + tilt)

    def write(self, f):
        for n, m in self.basis.items():
            b = self.arm.pose.bones[n]; loc, q, _ = m.decompose(); b.rotation_mode = "QUATERNION"
            if b.rotation_quaternion.dot(q) < 0: q.negate()
            b.location, b.rotation_quaternion = loc, q; b.keyframe_insert("location", frame=f); b.keyframe_insert("rotation_quaternion", frame=f)
        keys = self.body.data.shape_keys.key_blocks
        for name, units in FACE.items():
            for u in units: x = keys["face:" + u]; x.value = max(0, min(1, self.mood.get(name, 0))); x.keyframe_insert("value", frame=f)
        for u in self.units: x = keys["face:" + u]; x.value = max(0, min(1, self.mood.get(u, 0))); x.keyframe_insert("value", frame=f)

    # ---- clothes
    def dress(self, g):
        """Put one garment on. Ready-made ones follow the skeleton. The others are cloth and still have to fall."""
        if g["type"] == "ready": return self._ready(g)
        if g["type"] == "hood": return self._hood(g)
        if g["type"] == "band": return self._band(g)
        co, k = self.co, self.k; verts, faces, pins, belt = {"wrap": self._wrap, "scarf": self._scarf, "tails": self._tails}.get(g["type"], self._sewn)(g); verts = verts if g["type"] == "tails" else self._outside(verts, g.get("ease", .012) * .7)
        me = bpy.data.meshes.new(g["id"]); me.from_pydata(verts, [], faces); me.validate(); o = link(bpy.data.objects.new(f"{self.id}.{g['id']}", me))
        for r in (g.get("mat", "linen"), g.get("belt", "sash")): me.materials.append(region(r))
        for i, p in enumerate(me.polygons): p.use_smooth = True; p.material_index = int(i in belt)
        self._threads(me, verts, g)
        kd = KDTree(len(self.skin)); [kd.insert(co[i], i) for i in self.skin]; kd.balance()
        for i, v in enumerate(me.vertices):
            for n, w in ({"root": 1.0} if g["type"] == "tails" and g.get("from") == "belt" else {"head": 1.0} if g["type"] == "tails" or g["type"] == "scarf" and i in pins else self.weights[kd.find(v.co)[1]]).items():
                if n in self.rest: (o.vertex_groups.get(n) or o.vertex_groups.new(name=n)).add([i], w, "REPLACE")
        hold = o.vertex_groups.new(name="pin")
        for i in pins: hold.add([int(i)], pins[i] if isinstance(pins, dict) else 1.0, "REPLACE")
        o.modifiers.new("follow", "ARMATURE").object = self.arm
        c = o.modifiers.new("fall", "CLOTH"); s, q = c.settings, c.collision_settings; stiff = g.get("stiff", 1.0)
        s.vertex_group_mass = "pin"; s.quality = g.get("quality", 9); s.mass = g.get("mass", .18); s.air_damping = 1.2; s.tension_stiffness = s.compression_stiffness = 14 * stiff; s.shear_stiffness = 4 * stiff; s.bending_stiffness = .06 * stiff
        s.tension_damping = s.compression_damping = 6; s.shear_damping = 4; s.bending_damping = .5; q.use_collision = True; q.distance_min = .005; q.collision_quality = 5; q.use_self_collision = g.get("folds_on_itself", False); q.self_distance_min = .003; q.collection = self.touch
        for under in self.clothes:                                 # what goes on later lies on top of what was there
            if "fall" in under.modifiers and "solid" not in under.modifiers: solid(under); self.touch.objects.link(under)
        t = o.modifiers.new("thick", "SOLIDIFY"); t.thickness = g.get("thick", .003); t.offset = 1; m = o.modifiers.new("smooth", "SUBSURF"); m.levels = m.render_levels = 1
        self.clothes.append(o); return o

    def _threads(self, me, verts, g):
        """u goes round the body and v goes down the garment, 0 at the top edge. Stripes and hems in a look's weave follow these."""
        uv = me.uv_layers.new(name="threads"); z = [p[2] for p in verts]; top, low = max(z), min(z); cols = g.get("cols", 84)
        for f in me.polygons:
            us = [(i % cols) / cols if g["type"] == "wrap" else (math.atan2(verts[i][0], -verts[i][1]) / (2 * math.pi)) % 1 for i in f.vertices]; wrap = max(us) - min(us) > .5
            for l, i, u in zip(f.loop_indices, f.vertices, us): uv.data[l].uv = (u + (1 if wrap and u < .5 else 0), (top - verts[i][2]) / (top - low + 1e-9))

    def _hood(self, g):
        """A headcloth or a wig: a shell over the skull. Its edge starts above the brows and drops behind the ears. front, side and back are heights in metres above the brow and the ear."""
        k = self.k; m = {n: V(p) for n, p in self.marks.items()}; cols, rows = g.get("cols", 112), g.get("rows", 34); mid = np.array([0, self.rhead("head").y, m["ear"].z + .012 * k]); co = self.co[self.skin]; head = co[(co[:, 2] > m["mouth"].z) & (np.abs(co[:, 0]) < .12 * k)] - mid; far = np.linalg.norm(head, axis=1); unit = head / far[:, None]
        soft = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a)))); ease, flare = g.get("ease", .008), g.get("flare", .0); bag = g.get("bag", 0) * k; front, side, back = (g.get(n, d) * k for n, d in (("front", .026), ("side", .030), ("back", -.075))); verts, rail = [], []; knot = np.array([0, .09 * k, -.045 * k])
        for c in range(cols):
            phi = 2 * math.pi * c / cols; a = phi - math.pi / 2; turn = min(phi, 2 * math.pi - phi); edge = (m["brow1.L"].z + front) * (1 - soft(turn, .55, 1.35)) + (m["ear"].z + side) * soft(turn, .55, 1.35) * (1 - soft(turn, 1.8, 2.5)) + (m["ear"].z + back) * soft(turn, 1.8, 2.5); path = []
            for d in range(2, 91, 4):
                t = math.radians(d); u = np.array([math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)]); near = unit @ u > math.cos(math.radians(12)); path.append(mid + u * (float(far[near].max() if near.any() else far.max() * .92) + ease))
                if path[-1][2] < edge: break
            while path[-1][2] > edge: q = path[-1] + np.array([math.cos(a) * flare * .0022, math.sin(a) * flare * .0022, -.012]); path.append(q)
            if len(path) > 1: t = (path[-2][2] - edge) / max(1e-6, path[-2][2] - path[-1][2]); path[-1] = path[-2] + (path[-1] - path[-2]) * min(1, max(0, t))
            path = np.array(path); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
            rail.append([[np.interp(s[-1] * r / (rows - 1), s, path[:, i]) for i in range(3)] for r in range(rows)])
        rail = np.array(rail)
        for _ in range(g.get("smooth", 7)): rail = (np.roll(rail, 1, 0) + 2 * rail + np.roll(rail, -1, 0)) / 4; rail[:, 1:-1] = (rail[:, :-2] + 2 * rail[:, 1:-1] + rail[:, 2:]) / 4
        for c in range(cols):
            phi = 2 * math.pi * c / cols
            for r in range(rows):
                p = rail[c, r]; w = p - mid; out = w / (np.linalg.norm(w) + 1e-9)
                if g.get("folds"): d = w - knot; ang = math.atan2(d[2], d[0]) * g.get("count", 7) + .5 * math.sin(5 * phi); near = min(1, np.linalg.norm(d) / .07); p = p + out * g["folds"] * ((.45 * math.cos(2 * ang) - math.exp(-(math.sin(ang) / .30) ** 2)) * near) * min(1, r / 3) * (1 - .8 * soft(r / rows, .74, 1))
                q = r / (rows - 1)
                if g.get("puff"): p = p + out * (g["puff"] * soft(q, .30, .70) * (1 - soft(q, .80, .88)) + .0032 * abs(math.sin(phi * g.get("gathers", 34) / 2)) * soft(q, .40, .84) * (1 - soft(q, .85, .89)) + .0045 * soft(q, .88, .91) * (1 - soft(q, .97, 1.0)))      # gathered into a rolled band
                if bag: turn = min(phi, 2 * math.pi - phi); p = p + np.array([0, 1, -.35]) * bag * soft(turn, 1.7, 2.7) * soft(r / rows, .42, .82)      # the cloth that hangs behind the neck
                if g.get("strands"): p = p + out * g["strands"] * abs(math.sin(phi * g.get("count", 38) / 2)) * min(1, r / 6)
                verts.append(tuple(p))
        faces = [(((c + 1) % cols) * rows + r, c * rows + r, c * rows + r + 1, ((c + 1) % cols) * rows + r + 1) for c in range(cols) for r in range(rows - 1)] + [tuple(c * rows for c in range(cols))]; band = g.get("band", 2)
        me = bpy.data.meshes.new(g["id"]); me.from_pydata(verts, [], faces); o = link(bpy.data.objects.new(f"{self.id}.{g['id']}", me))
        for r in (g.get("mat", "cloth_a"), g.get("belt", "sash")): me.materials.append(region(r))
        uv = me.uv_layers.new(name="threads")
        for i, f in enumerate(me.polygons):
            f.use_smooth = True; r = i % (rows - 1); f.material_index = int(i < cols * (rows - 1) and r >= rows - 1 - band)
            for l, v in zip(f.loop_indices, f.vertices): uv.data[l].uv = ((v // rows) / cols, (v % rows) / (rows - 1))
        o.vertex_groups.new(name="head").add(list(range(len(verts))), 1.0, "REPLACE"); o.modifiers.new("follow", "ARMATURE").object = self.arm; t = o.modifiers.new("thick", "SOLIDIFY"); t.thickness = g.get("thick", .004); t.offset = 1; q = o.modifiers.new("smooth", "SUBSURF"); q.levels, q.render_levels = 0, 1; self.clothes.append(o)
        if g.get("locks"): self._locks(g, rail, mid)
        return o

    def _locks(self, g, rail, mid):
        """The locks of a wig: twisted cords in two rows over the dark cap, no two of the same length."""
        n, fat, long, round_ = g["locks"], g.get("lock", .0050) * self.k, 54, 8; cols = len(rail); rng = np.random.default_rng(11); verts, faces, uvs = [], [], []; unit = lambda v: v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9)
        for row in (1, 0):
            for j in range(n):
                c = ((j + .5 * row + rng.uniform(-.13, .13)) / n * cols) % cols; i, t = int(c), c % 1; path = rail[i] * (1 - t) + rail[(i + 1) % cols] * t; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; at = np.linspace(.015, rng.uniform(.96, 1.03) if row else rng.uniform(.84, .97), long) * s[-1]; p = np.stack([np.interp(at, s, path[:, a]) for a in range(3)], 1); p[:, 2] -= np.maximum(0, at - s[-1]); gap = np.interp(at, s, np.linalg.norm(rail[(i + 1) % cols] - rail[i], axis=1)) * cols / n; r = np.minimum(fat, .60 * gap) * (1 - .62 * np.clip((at / at[-1] - .90) / .10, 0, 1) ** 1.6)
                out = p - mid; out[:, 2] *= .35; way = unit(np.gradient(p, axis=0)); side = unit(np.cross(unit(out), way)); up = np.cross(way, side); middle = p + up * (g.get("thick", .004) + r * (.15 if row else .75))[:, None]; m = len(verts); one, turn = rng.random(), rng.uniform(0, 6.28)
                for a in range(round_): q = 2 * math.pi * a / round_; rr = r * (1 + .24 * np.cos(2 * q - 2 * math.pi * at / .017 + turn)); verts += [tuple(v) for v in middle + side * (math.cos(q) * rr)[:, None] + up * (math.sin(q) * rr * .85)[:, None]]; uvs += [(one, k / (long - 1)) for k in range(long)]
                faces += [(m + a * long + k, m + (a + 1) % round_ * long + k, m + (a + 1) % round_ * long + k + 1, m + a * long + k + 1) for a in range(round_) for k in range(long - 1)] + [tuple(m + a * long + long - 1 for a in range(round_))]
        me = bpy.data.meshes.new(g["id"] + "_locks"); me.from_pydata(verts, [], faces); me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); me.materials.append(region(g.get("mat", "hair"))); at = np.empty(len(me.loops), "i4"); me.loops.foreach_get("vertex_index", at); me.uv_layers.new(name="threads").data.foreach_set("uv", np.array(uvs, "f4")[at].ravel())
        o = link(bpy.data.objects.new(f"{self.id}.{g['id']}_locks", me)); o.pass_index = self.body.pass_index; o.vertex_groups.new(name="head").add(list(range(len(verts))), 1.0, "REPLACE"); o.modifiers.new("follow", "ARMATURE").object = self.arm; self.clothes.append(o)

    def _band(self, g):
        """A strip of cloth tied round the head, lower at the back, with a knot. Add tails for the loose ends."""
        k, m = self.k, {n: V(p) for n, p in self.marks.items()}; cols, rows, wide = 96, 7, g.get("wide", .034) * k; mid = np.array([0, self.rhead("head").y, m["ear"].z + .02 * k]); ears = set(self.of("ears", over=.05)); co = self.co[[i for i in self.skin if i not in ears]]; head = co[(co[:, 2] > m["ear"].z - .03 * k) & (np.abs(co[:, 0]) < .12 * k)]
        top, low = m["brow1.L"].z + g.get("front", .036) * k, m["ear"].z + g.get("back", .012) * k; rail = np.zeros((cols, rows, 3))
        for c in range(cols):
            a = 2 * math.pi * c / cols - math.pi / 2; turn = abs(a + math.pi / 2); turn = min(turn, 2 * math.pi - turn) / math.pi; z = top + (low - top) * (turn * turn * (3 - 2 * turn)); u = np.array([math.cos(a), math.sin(a)])
            for r in range(rows): h = z + wide * (.5 - r / (rows - 1)); near = head[np.abs(head[:, 2] - h) < .016 * k][:, :2] - mid[:2]; far = ((near @ u) - 2.2 * np.abs(near @ np.array([-u[1], u[0]]))).max(); rail[c, r] = [mid[0] + u[0] * far, mid[1] + u[1] * far, h]
        for _ in range(6): rail[..., :2] = (np.roll(rail, 1, 0) + 2 * rail + np.roll(rail, -1, 0))[..., :2] / 4
        verts, faces = [], []; full = lambda r: .0035 + .0045 * math.sin(math.pi * r / (rows - 1)) ** .6
        for c in range(cols):
            a = 2 * math.pi * c / cols - math.pi / 2
            for r in range(rows): verts.append(tuple(rail[c, r] + np.array([math.cos(a), math.sin(a), 0]) * (full(r) + .0012 * math.sin(r * 2.4 + 3 * a)) * k))
        faces = [(((c + 1) % cols) * rows + r, c * rows + r, c * rows + r + 1, ((c + 1) % cols) * rows + r + 1) for c in range(cols) for r in range(rows - 1)]; back = rail[cols // 2].mean(0); self.knot_at = back + np.array([0, .012 * k, 0])
        for x, y, z, sx, sy, sz in ((0, .010, 0, .014, .012, .017), (-.017, .008, .003, .015, .008, .011), (.017, .008, -.002, .015, .008, .011)):      # the knot: a lump and two ears
            n = len(verts); verts += [tuple(back + k * np.array([x + sx * math.sin(math.pi * i / 6) * math.cos(j * math.pi / 5), y + sy * math.sin(math.pi * i / 6) * math.sin(j * math.pi / 5), z + sz * math.cos(math.pi * i / 6)])) for i in range(7) for j in range(10)]; faces += [(n + i * 10 + j, n + (i + 1) * 10 + j, n + (i + 1) * 10 + (j + 1) % 10, n + i * 10 + (j + 1) % 10) for i in range(6) for j in range(10)]
        me = bpy.data.meshes.new(g["id"]); me.from_pydata(verts, [], faces); me.validate(); o = link(bpy.data.objects.new(f"{self.id}.{g['id']}", me)); me.materials.append(region(g.get("mat", "cloth_a")))
        for f in me.polygons: f.use_smooth = True
        o.vertex_groups.new(name="head").add(list(range(len(verts))), 1.0, "REPLACE"); o.modifiers.new("follow", "ARMATURE").object = self.arm; q = o.modifiers.new("smooth", "SUBSURF"); q.levels, q.render_levels = 0, 1; self.clothes.append(o); return o

    def _tails(self, g):
        """The two loose ends of a knotted cloth, and the knot. They hang, swing and catch the wind."""
        k = self.k; m = self.marks; belt = g.get("from") == "belt"
        if belt:
            z = k * HIPS * g.get("height", 1.06); own = [i for i in self.skin if abs(self.co[i][2] - z) < .04 and abs(self.co[i][0]) < .10 and self.co[i][1] < 0]; at = np.array([g.get("side", .02), self.co[own][:, 1].min() - g.get("out", .030), z])
        elif hasattr(self, "knot_at"): at = np.array(self.knot_at)
        else: at = np.array([0, self.crown.y + .088 * k + g.get("out", 0), m["ear"][2] + g.get("drop", -.040) * k])
        wide, long, rows, cols = g.get("wide", .060) * k, g.get("long", .30) * k, 22, 5; verts, faces, pins = [], [], {}
        for s in (-1, 1):
            n = len(verts)
            for r in range(rows + 1):
                t = r / rows
                for c in range(cols + 1): e = (c / cols - .5) * wide * (.35 + .75 * min(1, t * 2.4)); verts.append((at[0] + s * (.012 + .030 * t) + e, at[1] + (-1 if belt else 1) * (.010 + .030 * t + .006 * math.sin(c * 1.6)), at[2] - long * t * (1 if s < 0 else .84)))
            faces += [(n + r * (cols + 1) + c, n + r * (cols + 1) + c + 1, n + (r + 1) * (cols + 1) + c + 1, n + (r + 1) * (cols + 1) + c) for r in range(rows) for c in range(cols)]; pins.update({n + i: 1.0 for i in range(2 * (cols + 1))})
        self.knots = getattr(self, "knots", []) + [(at, g.get("mat", "cloth_a"))]; return verts, faces, pins, set()

    def _outside(self, pts, ease):
        """Cloth has to start outside the skin, or a leg ends up on the wrong side of it."""
        own = set(self.skin); tree = BVHTree.FromPolygons([V(c) for c in self.co], [p.vertices[:] for p in self.body.data.polygons if all(v in own for v in p.vertices)]); out = []
        for p in pts: at, n, _, d = tree.find_nearest(V(p)); out.append(tuple(at + n * ease) if d < .09 and (V(p) - at).dot(n) < ease else tuple(p))
        return out

    def _ready(self, g):
        """Suits, dresses, shoes, hats and hair from MakeHuman's free packs. They're cut to this skeleton, so they bend with it. The photo on them is boiled down to a few flat colours."""
        kind = g.get("kind", "clothes"); path = self.tools["asset"].find_asset_absolute_path(g["file"], asset_subdir=kind)
        if not path: sys.exit(f"{self.id} wears {g['id']}, but {g['file']} isn't installed. Unzip the CC0 pack into {self.tools['packs']}")
        had = {m.name for m in self.body.modifiers}; o = self.tools["human"].add_mhclo_asset(path, self.body, asset_type=kind, subdiv_levels=1, material_type="NONE", import_subrig=False); o.name = f"{self.id}.{g['id']}"; self.clothes.append(o)
        for m in self.body.modifiers:                              # skin under the clothes is hidden in the picture only. Hands and feet are still measured on the whole body
            if m.name not in had: m.show_viewport = False
        def named(file, key): words = [l.split(None, 1) for l in open(file, encoding="utf-8", errors="replace")]; hit = next((w[1].strip() for w in words if len(w) == 2 and w[0] == key), None); return hit and next((p for p in (os.path.join(os.path.dirname(file), hit), os.path.join(os.path.dirname(file), os.path.basename(hit))) if os.path.exists(p)), None)
        mat = named(path, "material"); pic = mat and named(mat, "diffuseTexture"); me = o.data; me.materials.clear()
        if kind == "hair" or not pic: me.materials.append(region(g.get("mat", "hair" if kind == "hair" else "cloth_a"), bpy.data.images.load(pic, check_existing=True) if kind == "hair" and pic else None)); return o
        parts = self._flat(me, pic, g.get("contrast", .30)); total = sum(a for _, _, a in parts); self.painted[g["id"]] = []
        for i, (colour, faces, area) in enumerate(parts):
            given = (g.get("mats") or [])[i:i + 1]; r = given[0] if given else next((n for n in REGIONS if n.startswith("own") and n not in self.own), "own8")
            if not given: paint = (g.get("colours") or [])[i:i + 1]; self.own[r] = paint[0] if paint else colour
            me.materials.append(region(r)); self.painted[g["id"]].append([r, colour, round(100 * area / total)])
            for f in faces: me.polygons[f].material_index = i
        return o

    @staticmethod
    def _flat(me, pic, contrast):
        """One flat colour for each sewn piece, and a second only where the photo changes a lot, like a shirt inside a jacket. Biggest part first."""
        img = bpy.data.images.load(pic); img.scale(512, 512); px = np.empty(512 * 512 * 4, "f4"); img.pixels.foreach_get(px); px = px.reshape(512, 512, 4)[..., :3]; bpy.data.images.remove(img); uv = np.empty(len(me.loops) * 2, "f4"); me.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2); rgb = np.empty((len(me.polygons), 3), "f4")
        for i, p in enumerate(me.polygons): q = uv[p.loop_start:p.loop_start + p.loop_total]; q = np.vstack([q.mean(0), (q + q.mean(0)) / 2]) % 1; rgb[i] = np.median(px[(q[:, 1] * 511).astype(int), (q[:, 0] * 511).astype(int)], 0)
        area = np.array([p.area for p in me.polygons]) + 1e-9; x = rgb @ np.array([[.30, .59, .11], [.5, -.5, 0], [.25, .25, -.5]], "f4").T; sides, near, part = {}, [[] for _ in rgb], np.full(len(rgb), -1); parts = []
        for p in me.polygons:
            for e in p.edge_keys: sides.setdefault(e, []).append(p.index)
        for a in sides.values():
            for i in a: near[i] += [j for j in a if j != i]
        for first in range(len(rgb)):
            if part[first] >= 0: continue
            piece, todo = [], [first]; part[first] = len(parts)
            while todo: i = todo.pop(); piece.append(i); new = [j for j in near[i] if part[j] < 0]; part[new] = len(parts); todo += new
            piece = np.array(piece); px3, w = x[piece], area[piece]; mids = [np.average(px3, 0, w)]
            for _ in range(2): mids.append(px3[(np.min([np.linalg.norm(px3 - m, axis=1) for m in mids], 0) * w ** .5).argmax()])
            for _ in range(12): who = np.argmin([np.linalg.norm(px3 - m, axis=1) for m in mids], 0); mids = [np.average(px3[who == i], 0, w[who == i]) if (who == i).any() else m for i, m in enumerate(mids)]
            for i in range(3):
                for j in range(i): who = np.where(who == i, j, who) if np.linalg.norm(mids[i] - mids[j]) < contrast else who
            at = {f: n for n, f in enumerate(piece.tolist())}
            for _ in range(4): who = np.array([max({*who[[at[j] for j in near[f]]].tolist(), who[n]}, key=lambda c: sum(who[at[j]] == c for j in near[f]) + (.6 if c == who[n] else 0)) if near[f] else who[n] for n, f in enumerate(piece.tolist())])      # no stray spots
            parts += [piece[who == c].tolist() for c in sorted(set(who.tolist()))]
        tone = lambda f: np.average(x[f], 0, area[f]); size = lambda f: float(area[f].sum()); parts.sort(key=size, reverse=True); whole = float(area.sum())
        spot = np.array([p.center for p in me.polygons]); mid = lambda f: np.average(spot[f], 0, area[f])
        for i in range(len(parts) - 1, 0, -1):                     # a left and a right shoe are one part
            twin = next((j for j in range(i) if np.linalg.norm(tone(parts[i]) - tone(parts[j])) < .05 and np.abs(mid(parts[i]) * (-1, 1, 1) - mid(parts[j])).max() < .03), None)
            if twin is not None: parts[twin] += parts.pop(i)
        while len(parts) > 1 and (len(parts) > 6 or size(parts[-1]) < .02 * whole): last = parts.pop(); best = min(parts, key=lambda f: np.linalg.norm(tone(f) - tone(last))); best += last          # buttons and hems join the nearest colour
        return [("#" + "".join(f"{int(np.clip(v, 0, 1) * 255):02X}" for v in np.average(rgb[f], 0, area[f])), f, size(f)) for f in sorted(parts, key=size, reverse=True)]

    def _wrap(self, g):
        """Linen wound round the hips. Heights are parts of the hip height: 1.11 is the waist, 0.55 is the knee."""
        rows, cols = g.get("rows", 26), g.get("cols", 84); keep = [i for i in self.skin if sum(w for n, w in self.weights[i].items() if n.startswith(("upperarm", "lowerarm", "wrist", "finger", "meta", "shoulder"))) < .1]
        co, hip, verts = self.co[keep], self.k * HIPS, []
        for r in range(rows + 1):
            t = r / rows; z = hip * (g["top"] + (g["bottom"] - g["top"]) * t); near = next((n for n in (np.abs(co[:, 2] - z) < d for d in (.02, .035, .05, .08)) if n.sum() > 15), np.abs(co[:, 2] - z) < .12); ring = co[near][:, :2]; mid = (ring.max(0) + ring.min(0)) / 2
            for c in range(cols):
                a = 2 * math.pi * c / cols - math.pi / 2; u = np.array([math.cos(a), math.sin(a)]); far = ((ring - mid) @ u).max()
                for d in (-.5, -.25, .25, .5): w = np.array([math.cos(a + d), math.sin(a + d)]); far = min(far, ((ring - mid) @ w).max() / max(.2, w @ u))
                rad = far + g.get("ease", .012) + g.get("flare", .05) * t; verts.append((mid[0] + u[0] * rad, mid[1] + u[1] * rad, z))
        faces = [(r * cols + c, (r + 1) * cols + c, (r + 1) * cols + (c + 1) % cols, r * cols + (c + 1) % cols) for r in range(rows) for c in range(cols)]
        hold = g.get("hold", 0); return verts, faces, {i: 1.0 if i < cols * 3 else hold for i in range(len(verts)) if i < cols * 3 or hold}, set(range(cols * g.get("belt_rows", 2)))      # hold ties the cloth loosely to the legs, so a kilt goes with the thighs when he sits

    def _scarf(self, g):
        """Cloth over the head with an oval opening for the face. length is how far below the chin it falls, in metres. The crown and the edge round the face stay put, the rest falls."""
        co, k, m = self.co[self.skin], self.k, {n: V(p) for n, p in self.marks.items()}; cols, crown, rows, ease = 88, 16, g.get("rows", 26), g.get("ease", .012); mid = np.array([0, self.rhead("head").y, m["ear"].z + .012 * k]); low = m["chin"].z - g.get("length", .22) * k
        head = co[(co[:, 2] > m["mouth"].z) & (np.abs(co[:, 0]) < .12 * k)] - mid; far = np.linalg.norm(head, axis=1); unit = head / far[:, None]; ways = [2 * math.pi * c / cols - math.pi / 2 for c in range(cols)]; grid = []
        for r in range(crown + 1):                                 # a dome: from the top of the head down to the ears
            t = math.radians(3 + 87 * r / crown); ring = []
            for a in ways: u = np.array([math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)]); close = unit @ u > math.cos(math.radians(13)); ring.append(mid + u * (float(far[close].max() if close.any() else far.max() * .9) + ease))
            grid.append(ring)
        wide = np.array([np.hypot(*(p[:2] - mid[:2])) for p in grid[-1]]); body = co[np.abs(co[:, 0]) < .25 * k]
        for r in range(1, rows + 1):                               # then straight down, wider where the shoulders are
            z = mid[2] + (low - mid[2]) * r / rows; ring = body[np.abs(body[:, 2] - z) < .014][:, :2] - mid[:2]
            wide = np.maximum(wide, [((ring @ (math.cos(a), math.sin(a))).max() + ease) if len(ring) else 0 for a in ways]); grid.append([np.array([mid[0] + math.cos(a) * w, mid[1] + math.sin(a) * w, z]) for a, w in zip(ways, wide)])
        for _ in range(2): grid = [[(grid[r][c - 1] + 2 * grid[r][c] + grid[r][(c + 1) % cols]) / 4 for c in range(cols)] for r in range(len(grid))]
        top, chin = m["brow1.L"].z + g.get("forehead", .030) * k, m["chin"].z - .014 * k; oval = lambda p: np.array([(p[0] - mid[0]) / (g.get("open", .064) * k), (p[2] - (top + chin) / 2) / ((top - chin) / 2)]); front = lambda p: p[1] < mid[1]; inside = lambda p: front(p) and np.hypot(*oval(p)) < 1
        faces = [(r * cols + c, (r + 1) * cols + c, (r + 1) * cols + (c + 1) % cols, r * cols + (c + 1) % cols) for r in range(len(grid) - 1) for c in range(cols)]; pts = [p.copy() for ring in grid for p in ring]; cut = [f for f in faces if not inside(sum(pts[i] for i in f) / 4)]; gone = {i for f in faces if inside(sum(pts[i] for i in f) / 4) for i in f}; rim = {i for f in cut for i in f} & gone
        for i in rim: e = oval(pts[i]); e /= max(1e-6, np.hypot(*e)); pts[i][0], pts[i][2] = mid[0] + e[0] * g.get("open", .064) * k, (top + chin) / 2 + e[1] * (top - chin) / 2          # the edge follows the oval, not the grid
        cut.append(tuple(reversed(range(cols)))); used = sorted({i for f in cut for i in f}); new = {i: n for n, i in enumerate(used)}; pins = {new[i]: 1.0 for i in used if i in rim or i < (crown - 1) * cols}
        return [tuple(pts[i]) for i in used], [[new[i] for i in f] for f in cut], pins, set()

    def _sewn(self, g):
        """A galabeya, a dress or a loose shirt, cut from the generator's own clothing shapes. sleeve runs from 0 to 1."""
        hip, me = self.k * HIPS, self.body.data; tights, skirt = set(self.of("helper-tights")), set(self.of("helper-skirt")); waist = hip * g.get("waist", 1.08); shoulder = abs(self.rhead("upperarm01.L").x)
        top, robe = g["type"] in ("shirt", "robe"), g["type"] == "robe"; hem = hip * g.get("hem", .12 if robe else .9); neck = self.rhead("neck01").z + g.get("neck", .02)
        import bmesh
        away = (self.rhead("wrist.L") - self.rhead("lowerarm01.L")).normalized(); cut = self.rhead("upperarm01.L").lerp(self.rhead("lowerarm01.L"), min(1, 2 * g.get("sleeve", 1))).lerp(self.rhead("wrist.L"), max(0, 2 * g.get("sleeve", 1) - 1))
        def part(pick, planes):
            bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
            for i, v in enumerate(bm.verts): v.co = V(self.co[i])
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in pick], context="VERTS")
            for at, out in planes: bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=at, plane_no=out, clear_outer=True)
            bm.normal_update(); bm.verts.index_update(); out = [v.co + v.normal * g.get("ease", .02) for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces]; bm.free(); return out
        up, flat = V((0, 0, 1)), V((0, 0, 0)); Z = lambda z: V((0, 0, z)); cuffs = [(cut, away), (V((-cut.x, cut.y, cut.z)), V((-away.x, away.y, away.z)))]
        if top: pts, F = part(tights, [(V((0, self.rhead("neck01").y, neck)), V((0, -.35, 1)).normalized()), (Z(waist if robe else hem), -up)] + cuffs)
        else: pts, F = part({i for i in tights if abs(self.co[i][0]) < shoulder * 1.05 or self.co[i][2] < hip * .8}, [(Z(waist), up), (Z(hip * (1 - .92 * g.get("leg", 1))), -up)])
        if robe:                                                   # sew the skirt to the upper part along the waist
            low, G = part(skirt, [(Z(waist + .02), up), (Z(hem), -up)]); n = len(pts); kd = KDTree(max(1, n)); [kd.insert(p, i) for i, p in enumerate(pts) if abs(p.z - waist) < .05]; kd.balance(); swap = {}
            for i, p in enumerate(low):
                if p.z > waist - .025:
                    hit = kd.find(p)
                    if hit[0] is not None and hit[2] < .07: swap[i] = hit[1]
            pts, F = pts + low, F + [list(dict.fromkeys(swap.get(i, i + n) for i in f)) for f in G]; F = [f for f in F if len(f) > 2]
        pins = {i for i, p in enumerate(pts) if (top and p.z > self.rhead("clavicle.L").z - .015 and abs(p.x) < shoulder * 1.02) or (not top and p.z > waist - .03)}
        near = {}                                                  # a piece that hangs from nothing would fall for ever, so leave it out
        for f in F:
            for i in f: near.setdefault(i, set()).update(f)
        held, todo = set(), [i for i in pins if i in near]
        while todo:
            i = todo.pop()
            if i not in held: held.add(i); todo += [j for j in near[i] if j not in held]
        order = sorted(held); new = {i: n for n, i in enumerate(order)}; bm = bmesh.new(); made = [bm.verts.new(pts[i]) for i in order]
        for f in {tuple(f) for f in F if all(i in held for i in f)}:
            if not bm.faces.get([made[new[i]] for i in f]): bm.faces.new([made[new[i]] for i in f])
        for near_waist, sides in ((True, 0), (False, 14)):         # a seam can leave holes. The neck, the cuffs and the hem stay open
            open_edges = [e for e in bm.edges if e.is_boundary and (not near_waist or robe and all(abs(v.co.z - waist) < .16 for v in e.verts))]; got = bmesh.ops.holes_fill(bm, edges=open_edges, sides=sides)["faces"]; bmesh.ops.triangulate(bm, faces=got)
        for _ in range(8 if robe else 0): bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if abs(v.co.z - waist) < .08 and not v.is_boundary], factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.verts.index_update(); F = [[v.index for v in f.verts] for f in bm.faces]; bm.free()
        cuff = {new[i]: .3 for i in held if abs(pts[i].x) > shoulder * 1.3 and top}      # sleeves go with the arm and still crease
        return [tuple(pts[i]) for i in order], F, {**cuff, **{new[i]: 1.0 for i in pins if i in held}}, set()


# ------------------------------------------------------------------ objects, camera and light

class World:
    def __init__(self, job): self.job, self.props, self.people, self.now, self.eye = job, {}, {}, 0, None

    def prop(self, spec):
        """An object is a few simple parts with one origin, plus named points and one handle."""
        root = link(bpy.data.objects.new(spec["id"], None)); parts = []
        if "build" in spec: import sets; spec["parts"] = sets.build(spec["build"], spec.get("options", {})) + spec.get("parts", [])
        for i, p in enumerate(spec["parts"]):
            if "tube" in p: vs, fs = self._tube(p["tube"], p.get("sides", 24), p.get("wound"), p.get("curved"))
            elif "box" in p: vs, fs = self._box(*p["box"])
            else: vs, fs = p["verts"], p["faces"]
            me = bpy.data.meshes.new(f"{spec['id']}.{i}"); turn = Matrix.Translation(V(p.get("at", (0, 0, 0)))) @ facing(p.get("z", (0, 0, 1)), p.get("x", (1, 0, 0))).to_4x4()
            me.from_pydata([tuple(turn @ V(v)) for v in vs], [], fs)
            if p.get("tex"): uv = me.uv_layers.new(name="art"); uv.data.foreach_set("uv", np.array(p["uv"], "f4").ravel())
            me.validate(); me.materials.append(region(p["mat"], art=p.get("tex"), relief=p.get("relief", 0))); o = link(bpy.data.objects.new(me.name, me)); o.parent = root; parts.append(o)
            if "tube" in p or p.get("smooth"):
                for f in me.polygons: f.use_smooth = len(f.vertices) <= 4
        self.props[spec["id"]] = {"spec": spec, "root": root, "parts": parts, "m": Matrix.Identity(4)}

    @staticmethod
    def _tube(rings, n, wound=None, curved=False):
        """Rings of (height, radius). wound is (bands, depth) for cloth or rope that goes round and round."""
        if curved:                                                 # a jar or a lamp: a smooth line through the given rings
            R = np.array(rings, float); P = np.vstack([2 * R[0] - R[1], R, 2 * R[-1] - R[-2]]); rings = [tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)) for a, b, c, d in zip(P, P[1:], P[2:], P[3:]) for t in np.linspace(0, 1, 7)[:-1]] + [tuple(R[-1])]; rings = [(z, max(0, r)) for z, r in rings]
        bump = lambda i, z: wound[1] * abs(math.sin(math.pi * (z / .022 + wound[0] * i / n))) if wound else 0
        vs = [((r + bump(i, z) * (r > .02)) * math.cos(2 * math.pi * i / n), (r + bump(i, z) * (r > .02)) * math.sin(2 * math.pi * i / n), z) for z, r in rings for i in range(n)]; last = (len(rings) - 1) * n
        return vs, [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rings) - 1) for i in range(n)] + [tuple(reversed(range(n))), tuple(range(last, last + n))]

    @staticmethod
    def _box(a, b):
        (x, y, z), (X, Y, Z) = a, b
        return [(x, y, z), (X, y, z), (X, Y, z), (x, Y, z), (x, y, Z), (X, y, Z), (X, Y, Z), (x, Y, Z)], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]

    def point(self, p, who=None):
        """A place: three numbers, or a name such as chisel.tip or carver.face. Numbers in a pose are the person's own space."""
        if isinstance(p, dict): return V(self.point(p["from"], who)).lerp(V(self.point(p["to"], who)), p["part"])      # on the way from one thing to another
        if not isinstance(p, str): return who.base @ (V(p) * who.k) if who else V(p)
        if p == "camera": return self.eye(self.now) if self.eye else who.base @ V((0, -2.5, 1.5)) if who else V((0, -3, 1.5))      # somebody who looks at us
        owner, _, part = p.partition(".")
        if owner in self.props: x = self.props[owner]; return x["m"] @ V(x["spec"].get("points", {}).get(part, (0, 0, 0)))
        a = self.people[owner]; return {"face": lambda: (a.head("eye.L") + a.head("eye.R")) / 2, "chest": lambda: a.head("spine01")}.get(part, lambda: a.head(part))()

    def move(self, pid, key):
        """z is the object's long axis and x its front. A key can also put one of its points on another object's point."""
        r = facing(key.get("z", (0, 0, 1)), key.get("x", (1, 0, 0)))
        spec = self.props[pid]["spec"]; at = V(self.point(key["at"])) - r @ V(spec.get("points", {}).get(key.get("by", ""), (0, 0, 0)))
        self.props[pid]["m"] = Matrix.Translation(at) @ r.to_4x4(); self.props[pid]["root"].matrix_world = self.props[pid]["m"]

    def wear(self):
        """Hats, turbans, glasses: whatever is fixed to a bone. on is clerk.head, at counts from the top of the head in metres."""
        for pid, x in self.props.items():
            if "on" not in x["spec"]: continue
            who, _, bone = x["spec"]["on"].partition("."); who = self.people[who]; bone = bone or "head"; a = V(x["spec"].get("sit", (0, 0, 0))) * who.k; top = V((0, who.crown.y, who.crown.z)) if bone == "head" else who.rhead(bone)
            x["m"] = who.pose[bone] @ who.rest[bone].inverted() @ Matrix.Translation(top + a) @ Matrix.Rotation(math.radians(x["spec"].get("tip", 0)), 4, "X") @ Matrix.Diagonal((*(V(x["spec"].get("stretch", (1, 1, 1))) * who.wide), 1)); x["root"].matrix_world = x["m"]

    def at(self, f):
        """Put every object where it belongs in frame f. Between two keys it turns the short way and travels along an arc."""
        self.now = f
        for pid in self.order:
            if "on" in self.props[pid]["spec"]: continue
            keys, t, a, b = self.moves[pid], None, None, None
            for a, b in zip(self.moves[pid], self.moves[pid][1:]):
                if a["f"] < f < b["f"]: t = EASE[b.get("ease", "soft")]((f - a["f"]) / (b["f"] - a["f"])); break
            if t is None: self.move(pid, keys[0] if f <= keys[0]["f"] else next((k for k in reversed(keys) if k["f"] <= f), keys[-1])); continue
            self.move(pid, a); p, q, _ = self.props[pid]["m"].decompose(); self.move(pid, b); P, Q, _ = self.props[pid]["m"].decompose(); bow = b.get("arc", 0); bow = V(bow) if isinstance(bow, (list, tuple)) else V((0, 0, bow))
            self.props[pid]["m"] = Matrix.Translation(p.lerp(P, t) + bow * 4 * max(0, t) * max(0, 1 - t)) @ q.slerp(Q, max(0, min(1, t))).to_matrix().to_4x4(); self.props[pid]["root"].matrix_world = self.props[pid]["m"]

    def handle(self, pid, at):
        x = self.props[pid]; h = x["spec"]["handle"]; a, b = x["m"] @ V(h["from"]), x["m"] @ V(h["to"]); return a.lerp(b, at), (b - a).normalized(), h["r"]

    def tree(self, pid):
        vs, fs = [], []
        for o in self.props[pid]["parts"]:
            n = len(vs); vs += [self.props[pid]["m"] @ v.co for v in o.data.vertices]; fs += [tuple(n + i for i in p.vertices) for p in o.data.polygons]
        return BVHTree.FromPolygons(vs, fs)

    def grip(self, who, s, h):
        """A hand keeps the same hold on an object for the whole take."""
        g = who.grips[(s, h["hold"])]; c, axis, r = self.handle(h["hold"], g["at"]); m = self.props[h["hold"]]["m"].to_3x3()
        return who.seat(s, c, axis * g["thumb"], m @ g["facing"], r)

    def choose_grip(self, who, s, h, poses):
        """Try the hold from every side in every key and keep the one that strains the arm least."""
        pid, best = h["hold"], (1e9, None); thumbs = (h["thumb"],) if "thumb" in h else (1, -1)
        for thumb in thumbs:
            for deg in range(0, 360, 15):
                cost = 0
                for f, pose in poses:
                    self.at(f)
                    c, axis, r = self.handle(pid, h.get("at", .5)); m = self.props[pid]["m"].to_3x3(); base = m.inverted() @ axis; local = base.orthogonal().normalized(); local = Matrix.Rotation(math.radians(deg), 3, base) @ local
                    who.strike({k: v for k, v in pose.items() if k not in ("hands", "head", "eyes")}, self); wrist, rot = who.seat(s, c, axis * thumb, m @ local, r); who.shrug(s, wrist)
                    spin = who.spun("root"); e = who.limb("arm", s, wrist, spin @ V(h.get("elbow", (.75 if s == "L" else -.75, .75, -.55))), rot, solve_only=True)
                    cost += (e["twist"] / 65) ** 2 + (e["bend"] / 45) ** 2 + e["short"] * 400 + max(0, abs(e["twist"]) - 95) + max(0, e["bend"] - 65)
                if cost < best[0]: best = (cost, dict(facing=local, thumb=thumb, at=h.get("at", .5)))
        who.grips[(s, pid)] = best[1]; f, pose = poses[0]; self.at(f)
        who.strike({k: v for k, v in pose.items() if k != "hands"}, self); wrist, rot = self.grip(who, s, h); who.shrug(s, wrist); who.limb("arm", s, wrist, V(h.get("elbow", (.75 if s == "L" else -.75, .75, -.55))), rot)
        best[1]["fingers"] = who.close(s, self.tree(pid)); return round(best[0] / len(poses), 2)


# ------------------------------------------------------------------ time

EASE = {"line": lambda t: t, "soft": lambda t: t * t * (3 - 2 * t), "slow_out": lambda t: t * t, "slow_in": lambda t: 1 - (1 - t) ** 2, "fall": lambda t: t * t, "snap": lambda t: t ** 3.2,
        "over": lambda t: 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2, "hold": lambda t: 0 if t < 1 else 1}

def mix(a, b, t):
    if isinstance(a, dict) and isinstance(b, dict): return {k: mix(a[k], b[k], t) if k in a and k in b else a.get(k, b.get(k)) if t < .5 or k not in b else b[k] for k in {**a, **b}}
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool): return a + (b - a) * t
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)) and len(a) == len(b): return [mix(x, y, t) for x, y in zip(a, b)]
    return a if t < .5 else b

def blend(keys, f):
    """keys: [{'f': frame, 'ease': how it arrives, ...}]. Before the first and after the last, the pose holds."""
    if f <= keys[0]["f"]: return keys[0]
    for a, b in zip(keys, keys[1:]):
        if f <= b["f"]:
            t = EASE[b.get("ease", "soft")]((f - a["f"]) / max(1e-6, b["f"] - a["f"])); out = mix(a, b, t)
            for h in out.get("hands", {}).values():                # a hand travels on a curve when the key says how high
                if b.get("arc") and isinstance(h.get("at"), list): h["at"] = [h["at"][0], h["at"][1], h["at"][2] + b["arc"] * 4 * t * (1 - t)]
            return out
    return keys[-1]

LEAD = {"eyes": 6, "head": 3, "face": 2, "spine": 0, "root": 0, "feet": 0, "hands": -2}       # eyes first, then the head, the trunk, and the hand last

def pose_at(keys, f, world, who):
    out = {}
    for part, early in LEAD.items():
        p = blend(keys, f + early if len(keys) > 1 else f)
        if part in p: out[part] = p[part]
    for part in ("eyes",):                                         # a look between two named things travels through the space between them
        for a, b in zip(keys, keys[1:]):
            g = f + LEAD[part]
            if a["f"] < g < b["f"] and part in a and part in b: t = EASE["soft"](min(1, (g - a["f"]) / min(4, b["f"] - a["f"]))); out[part] = list(V(world.point(a[part], who)).lerp(V(world.point(b[part], who)), t)); out[part] = list(who.base.inverted() @ V(out[part]) / who.k)
    life = who.spec.get("alive", 1)
    if life:
        n = sum(map(ord, who.id)); w = lambda every, k: math.sin(2 * math.pi * (f / 24 / every + (n * k % 97) / 97)); breath = w(3.6, 13) + .25 * w(1.8, 13)
        sp = dict(out.get("spine", {})); sp["bend"] = sp.get("bend", 0) - .75 * life * breath; sp["side"] = sp.get("side", 0) + .5 * life * w(5.3, 29); out["spine"] = sp; r = dict(out["root"]); r["at"] = [r["at"][0] + .0022 * life * w(6.1, 7), r["at"][1], r["at"][2] + .0014 * life * breath]; out["root"] = r
        if out.get("hands"): out["hands"] = {s: dict(h, at=[h["at"][0], h["at"][1], h["at"][2] + .0030 * life * breath]) if isinstance(h.get("at"), (list, tuple)) and "hold" not in h and not h.get("still") else h for s, h in out["hands"].items()}
        beat = 74 + n % 41; near = (f + n * 7) % beat; shut = {0: .5, 1: 1.0, 2: .85, 3: .35}.get(near, 0) if who.spec.get("blinks", True) and not any(abs(f - k) < 6 for k in KEYS) else 0      # nobody blinks in a frame that gets painted
        if shut: out["face"] = dict(out.get("face", {}), shut=max(shut, out.get("face", {}).get("shut", 0)))
    if "head" in out and keys[-1] is not keys[0]:
        for a, b in zip(keys, keys[1:]):
            g = f + LEAD["head"]
            if a["f"] < g < b["f"] and a.get("head", {}).get("look") is not None and b.get("head", {}).get("look") is not None:
                t = EASE[b.get("ease", "soft")]((g - a["f"]) / (b["f"] - a["f"])); out["head"] = dict(out["head"], look=list(who.base.inverted() @ V(world.point(a["head"]["look"], who)).lerp(V(world.point(b["head"]["look"], who)), t) / who.k))
    return out


# ------------------------------------------------------------------ layers

def set_up(job):
    s = bpy.context.scene; r = s.render; s.world = bpy.data.worlds.new("dark"); s.world.color = (0, 0, 0)
    for n in (s.world.node_tree.nodes if s.world.node_tree else ()):  # a new world in Blender 5 glows faintly, and with one sample a pixel that glow is speckle on every tone edge
        if n.type == "BACKGROUND": n.inputs["Color"].default_value = (0, 0, 0, 1); n.inputs["Strength"].default_value = 0
    r.engine = "CYCLES"; c = s.cycles; c.samples = 1; c.use_adaptive_sampling = c.use_denoising = False; c.max_bounces = 0; c.pixel_filter_type = "BOX"; c.filter_width = .01; c.device = "CPU"
    if job.get("gpu", True):
        try:
            p = bpy.context.preferences.addons["cycles"].preferences
            for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
                try: p.compute_device_type = kind
                except TypeError: continue
                p.get_devices(); cards = [d for d in p.devices if d.type == kind]
                if cards:
                    for d in p.devices: d.use = d.type == kind
                    c.device = "GPU"; print("rendering on", cards[0].name); break
        except Exception as err: print("rendering on the processor:", err)
    r.film_transparent = True; r.resolution_x, r.resolution_y = job["size"]; r.resolution_percentage = int(100 * job.get("scale", 2)); r.use_persistent_data = True
    v = s.view_layers[0]; v.use_pass_combined = v.use_pass_z = False; v.use_pass_normal = v.use_pass_position = v.use_pass_material_index = v.use_pass_object_index = v.use_pass_diffuse_direct = True
    if job["look"]["style"] == "cinema": v.use_pass_diffuse_color = v.use_pass_uv = True
    for i in range(len(KEYS)): a = v.aovs.add(); a.name = f"key{i}"; a.type = "COLOR"
    i = r.image_settings
    if hasattr(i, "media_type"): i.media_type = "MULTI_LAYER_IMAGE"
    i.file_format, i.color_depth, i.exr_codec = "OPEN_EXR_MULTILAYER", "32", "NONE"
    if hasattr(i, "use_exr_interleave"): i.use_exr_interleave = True
    cam = link(bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))); cam.data.sensor_fit = "VERTICAL" if job["size"][1] > job["size"][0] else "HORIZONTAL"; s.camera = cam
    sun = bpy.data.lights.new("lamp", "SUN"); sun.energy = math.pi; sun.angle = 0; lamp = link(bpy.data.objects.new("lamp", sun)); lamp.rotation_euler = (-V(job["lamp"]["from"])).to_track_quat("-Z", "Y").to_euler()
    return cam

def framed(k, world, job, cam):
    """A camera that is described by what it sees. see is somebody's head («first.head»), chest up («first.bust»), a whole person («first») or «all». put is [x, y, high]: where the middle of that sits in the finished picture and how many pixels high it is.
    side is how many degrees the camera stands round from the front, towards the person's left, and up how many degrees above the level. The camera looks straight along that line, so nothing leans."""
    W, H = job["size"]; over = job.get("over", 1); x, y, high = k["put"]; dx, dy = x - W / over / 2, H / over / 2 - y; px = k.get("lens", 60) / (cam.data.sensor_height if H > W else cam.data.sensor_width) * max(W, H); name, _, part = k["see"].partition("."); who = world.people.get(name); a = math.radians(k.get("up", 0))
    if not who and name != "all": sys.exit(f"the camera should see {k['see']}, and there's nobody called {name} in this shot. Use a name from people, or «all»")
    way = about((0, 0, 1), k.get("side", 0)) @ ((who.base.to_3x3() if who else Matrix.Identity(3)) @ V((0, -1, 0))); way = (way * math.cos(a) + V((0, 0, math.sin(a)))).normalized(); f = -way; r = f.cross(V((0, 0, 1))).normalized(); u = r.cross(f); q = []
    for w in [who] if who else world.people.values():
        m = w.pose["head"] @ w.rest["head"].inverted(); q += [m @ p for p in w.skull()]
        if part == "bust": q += [w.head("spine02")]
        if not part: q += [w.head(n) for n in ("root", "wrist.L", "wrist.R", "lowerarm01.L", "lowerarm01.R", "lowerleg01.L", "lowerleg01.R", "foot.L", "foot.R")] + [w.tail(f"toe3-3.{s}") for s in "LR"]
    if part == "head": size = (q[0] - q[1]).length; mid = (q[0] + q[1]) / 2; d = px * size / high; sx, sy = -dx * d / px, -dy * d / px      # by the head's real size, so a head that looks down doesn't pull the camera closer
    else:
        mid = sum(q, V((0, 0, 0))) / len(q); A = np.array([[(p - mid).dot(e) for e in (r, u, f)] for p in q]); d, sx, sy = 3.0, 0.0, 0.0
        for _ in range(40): z = d + A[:, 2]; X, Y = px * (A[:, 0] - sx) / z, px * (A[:, 1] - sy) / z; sx += ((X.max() + X.min()) / 2 - dx) * d / px; sy += ((Y.max() + Y.min()) / 2 - dy) * d / px; d = max(.3 - A[:, 2].min(), d * (float(np.ptp(Y)) / high) ** .8)
    at = mid + way * d + r * sx + u * sy; return {"from": list(at), "at": list(at + f * d), "focus": k.get("focus") or (f"{name}.head" if who else list(mid))}

def aim(cam, k, world):
    at, to = V(world.point(k["from"])), V(world.point(k["at"])); cam.location = at; cam.rotation_euler = (to - at).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = k.get("lens", 60)

def seen(cam, points, job):
    from bpy_extras.object_utils import world_to_camera_view as view
    w, h = job["size"]; out = [view(bpy.context.scene, cam, V(p)) for p in points]; return [[p.x * w, (1 - p.y) * h] for p in out]

def crop(cam, job, world, falls, frames):
    """The part of the frame that holds people, objects and their shadows, over the whole shot. A camera that moves gets the full frame."""
    w, h = (int(x * job.get("scale", 2)) for x in job["size"]); full = [0, 0, w, h]
    if len(job["camera"]["keys"]) > 1 or job.get("whole") or job["look"].get("ground", "shadow") != "shadow" and job["look"]["style"] != "cinema": return full
    lamp, pts = V(job["lamp"]["from"]).normalized(), []
    aim(cam, job["camera"]["keys"][0], world); bpy.context.view_layer.update()
    for f in frames:
        for p in world.props.values():
            if p["spec"].get("set") or p["spec"]["id"] == "floor" or p["parts"][0].data.materials[0].name in ("floor", "wall"): continue
            m = p["path"][f]; pts += [m @ V(c) for o in p["parts"] for c in o.bound_box]
        for shapes in falls.values(): a = shapes[f].reshape(-1, 3)[::23]; pts += [V(x) for x in a]
        for who in world.people.values(): pts += who.path[f]
    if not pts: return full
    if job["look"]["style"] == "cinema":                           # shadows also fall on walls and steps, so follow them to whatever they hit
        hard = [(t, i) for p in world.props.values() if p["spec"].get("set") for t, i in ((BVHTree.FromPolygons([p["m"] @ v.co for o in p["parts"] for v in o.data.vertices], _faces(p["parts"])), 0),)]
        for p in pts[::7]:
            hits = [h for h in (t.ray_cast(p - lamp * .02, -lamp, 14)[0] for t, _ in hard) if h]; pts = pts + [min(hits, key=lambda h: (h - p).length)] if hits else pts
    else: pts += [p - lamp * (p.z / max(.15, lamp.z)) for p in pts if p.z > 0]
    xy = np.array(seen(cam, pts, job)) * job.get("scale", 2); pad = .05 * w
    x0, y0 = (max(0, int((v - pad) // 16 * 16)) for v in xy.min(0)); x1, y1 = (int(-(-(v + pad) // 16) * 16) for v in xy.max(0)); return [x0, y0, min(w, x1), min(h, y1)]

def _faces(parts):
    out, n = [], 0
    for o in parts: out += [tuple(n + i for i in p.vertices) for p in o.data.polygons]; n += len(o.data.vertices)
    return out

def blow(job, first):
    """Wind for cloth: a direction with its strength as length, in arbitrary units (1 is a breeze), and how uneven it is."""
    w = job.get("wind")
    if not w: return
    d = V(w["to"]); bpy.ops.object.effector_add(type="WIND", location=-d.normalized() * 6); o = bpy.context.object; o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); o.field.strength = d.length * 260; o.field.noise = w.get("gusts", 1.5); o.field.flow = .5; o.field.seed = w.get("seed", 1)

def solid(o, grip=12):
    o.modifiers.new("solid", "COLLISION"); c = o.collision; c.thickness_outer, c.thickness_inner, c.cloth_friction = .004, .02, grip


def pin(world, falls, f, n):
    """Write down where every spot of everything is in frame f. A painting of that frame can then follow the surface wherever it goes."""
    def note(me, co): a = me.attributes.get(f"key{n}") or me.attributes.new(f"key{n}", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.asarray(co, "f4").ravel())
    for who in world.people.values():
        for o in (who.body, *who.clothes):
            if o.name in falls: note(o.data, falls[o.name][f]); continue
            hidden = [m for m in o.modifiers if m.type != "ARMATURE" and m.show_viewport]
            for m in hidden: m.show_viewport = False
            bpy.context.view_layer.update(); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; co = np.empty(len(e.vertices) * 3, "f4"); e.vertices.foreach_get("co", co); m = np.array(o.matrix_world); note(o.data, co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
            for x in hidden: x.show_viewport = True
        for c in who.coats: note(c.o.data, c.now)
    for p in world.props.values():
        m = np.array(p["m"])
        for o in p["parts"]: co = np.empty(len(o.data.vertices) * 3, "f4"); o.data.vertices.foreach_get("co", co); note(o.data, co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])

def settle(cloths, first, length):
    """Let the cloth fall from standing into the first pose and on through the shot. Every shape is kept, because Blender throws its own cache away when anything else moves."""
    s, shapes = bpy.context.scene, {o.name: [] for o in cloths}
    if not cloths: return shapes
    for o in cloths: o.modifiers["thick"].show_viewport = o.modifiers["smooth"].show_viewport = False
    for f in range(1, first + length):
        s.frame_set(f)
        if f < first: continue
        dg = bpy.context.evaluated_depsgraph_get()
        for o in cloths: e = o.evaluated_get(dg).data; a = np.empty(len(e.vertices) * 3, "f4"); e.vertices.foreach_get("co", a); shapes[o.name].append(a)
    for o in cloths:
        for n in ("follow", "fall", "solid"):
            if n in o.modifiers: o.modifiers.remove(o.modifiers[n])
    return shapes


# ------------------------------------------------------------------ jobs

def take(job):
    """Every drawing of one shot, plus the places where things touch, measured on the finished bodies."""
    started, tools, world, first = time.time(), mpfb(), World(job), 101           # ninety frames to get from standing into the first pose and let the cloth settle
    tools["cinema"] = job["look"]["style"] == "cinema"; KEYS[:] = [k["f"] for k in job.get("keys", [])]; s = bpy.context.scene; cam = set_up(job); length = job["length"]; s.frame_start, s.frame_end = 1, first + length; blow(job, first)
    for p in job.get("props", []): world.prop(p)
    for i, spec in enumerate(job["people"]):
        who = world.people[spec["id"]] = Person(spec, tools); who.body.pass_index = i + 1; who.keys = spec["keys"]
    world.moves = {p["id"]: p.get("keys") or [{"f": 0, "at": (0, 0, 0)}] for p in job.get("props", [])}
    world.order = sorted(world.moves, key=lambda p: any(isinstance(k["at"], str) for k in world.moves[p]))       # an object that touches another one moves after it
    report = {"grips": {}, "strain": {}, "sizes": {w.id: w.measure() for w in world.people.values()}}
    for who in world.people.values():
        for side in "LR":
            held = {}
            for k in who.keys:
                h = k.get("hands", {}).get(side)
                if h and "hold" in h: held.setdefault(h["hold"], []).append((k["f"], h, k))
            for pid, uses in held.items():
                report["grips"][f"{who.id}.{side}.{pid}"] = world.choose_grip(who, side, uses[0][1], [(f, k) for f, _, k in uses])
    views = job["camera"]["keys"]
    for _ in range(2):                                             # twice, because somebody who looks into the camera has to know where it is
        for k in views:
            if "see" in k:
                world.at(k["f"]); [who.strike(pose_at(who.keys, k["f"], world, who), world) for who in world.people.values()]; k.update(framed(k, world, job, cam))
        world.eye = lambda f: V(world.point(blend(views, f)["from"]))
    for f in range(length):
        world.at(f)
        for who in world.people.values():
            strain = who.strike(pose_at(who.keys, f, world, who), world)
            for part, e in strain.items():
                w = report["strain"].setdefault(f"{who.id}.{part}", {"short_mm": 0, "twist": 0, "bend": 0}); w["short_mm"] = max(w["short_mm"], round(e["short"] * 1000)); w["twist"] = max(w["twist"], round(abs(e["twist"]))); w["bend"] = max(w["bend"], round(e["bend"]))
            if f == 0:                                             # sits or bends with the arms out of the way, then brings them in, so no sleeve or kilt gets caught on a wrist
                start = pose_at(who.keys, 0, world, who); high = start["root"]["at"][2]; who.write(76); away = {s: {"at": [sg * .60 + start["root"]["at"][0], start["root"]["at"][1] - .30, high + .42], "palm": [0, -.2, -1], "point": [sg, -.5, 0], "shape": "rest"} for s, sg in (("L", 1), ("R", -1))}
                who.strike(dict(start, hands=away), world); who.write(52); who.wait(start); who.write(1); who.strike(start, world)
            who.write(first + f); who.__dict__.setdefault("path", []).append([p + d for n in ("head", "spine03", "wrist.L", "wrist.R", "foot.L", "foot.R", "lowerarm01.L", "lowerarm01.R", "lowerleg01.L", "lowerleg01.R") for p in (who.tail(n),) for d in (V((0, 0, .14)), V((.14, .14, -.02)), V((-.14, -.14, -.02)))])
        world.wear()
        for pid in world.order:
            o = world.props[pid]["root"]; o.rotation_mode = "QUATERNION"; loc, q, big = world.props[pid]["m"].decompose(); o.scale = big
            if o.rotation_quaternion.dot(q) < 0: q.negate()
            world.props[pid].setdefault("path", []).append(world.props[pid]["m"].copy()); o.location, o.rotation_quaternion = loc, q; o.keyframe_insert("location", frame=first + f); o.keyframe_insert("rotation_quaternion", frame=first + f)
    cloths = []
    hard = []
    for i, (pid, p) in enumerate(world.props.items()):
        for o in p["parts"]:
            o.pass_index = 100 + i
            if p["spec"].get("solid"): solid(o); hard.append(o)
    for who in world.people.values():
        solid(who.body, min([g.get("slip", 12) for g in who.spec.get("wears", [])] or [12])); who.touch = bpy.data.collections.new(who.id + ".touch"); s.collection.children.link(who.touch); [who.touch.objects.link(o) for o in (who.body, *hard)]      # cloth feels its own body and the furniture, never somebody else
        for g in who.spec.get("wears", []): o = who.dress(g); o.pass_index = who.body.pass_index; cloths += [o] * ("fall" in o.modifiers); who.headwear += [(o, g)] * (g["type"] in ("hood", "band", "scarf"))
        report.setdefault("clothes", {}).update({f"{who.id}.{n}": p for n, p in who.painted.items()})
    for o in cloths: c = o.modifiers["fall"].point_cache; c.frame_start, c.frame_end = 1, first + length
    falls = settle(cloths, first, length)
    if tools["cinema"]:                                            # hairs come last, when it is known what they are under and how close the camera gets
        import hair
        for who in world.people.values():
            near = 1e9
            for f in sorted({0, length // 2, length - 1, *KEYS}): world.at(f); who.strike(pose_at(who.keys, f, world, who), world); near = min(near, (world.eye(f) - who.head("head")).length)
            px = near / (max(k.get("lens", 60) for k in views) / (cam.data.sensor_height if job["size"][1] > job["size"][0] else cam.data.sensor_width) * max(job["size"])); closeness(who, px)
            if who.spec.get("strands", True): who.coats, who.grown = hair.grow(who, px, region, link)
            print(f"{who.id}: {px * 1000:.2f} mm to a pixel, {sum(len(c.tri) for c in who.coats)} hairs ({', '.join(who.grown) or 'none'})")
    print(f"posed and dressed in {time.time() - started:.0f} s"); anchors, touch, drawings, running, seen_from = {}, {}, [], [], {}
    here = os.path.dirname(os.path.abspath(__file__)); raw = os.path.join(job["out"], "raw"); os.makedirs(raw, exist_ok=True); cinema = job["look"]["style"] == "cinema"; fast = raw
    if cinema and os.path.isdir("/dev/shm") and not job.get("keep_raw"): fast = f"/dev/shm/batata-{os.getpid()}"; os.makedirs(fast, exist_ok=True)
    painter = subprocess.Popen([job["python"], os.path.join(here, "paint.py"), "--serve"] + ["--keep"] * bool(job.get("keep_raw")), stdin=subprocess.PIPE, text=True) if cinema else None
    only = job.get("only"); wanted = [f for f in range(0, length, job.get("on", 2)) if only is None or f in only]
    box = crop(cam, job, world, falls, wanted); W, H = (int(x * job.get("scale", 2)) for x in job["size"]); r = s.render; r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = (box[0] + .25) / W, min(1, (box[2] + .25) / W), (H - box[3] + .25) / H, min(1, (H - box[1] + .25) / H)
    alone = cinema and box != [0, 0, W, H]; todo = [("key", i, k) for i, k in enumerate(KEYS)] + ([None] if alone else []) + ([] if job.get("only_keys") else list(wanted)); live = [o for w in world.people.values() for o in (w.body, *w.clothes, *(c.o for c in w.coats))] + [o for p in world.props.values() if not p["spec"].get("set") for o in p["parts"]]
    def stage(f):
        """Everybody and everything where they belong in frame f."""
        s.frame_set(first + f); world.at(f)
        for o in cloths: o.data.vertices.foreach_set("co", falls[o.name][f]); o.data.update()
        for who in world.people.values(): who.strike(pose_at(who.keys, f, world, who), world)
        world.wear(); aim(cam, blend(job["camera"]["keys"], f), world); bpy.context.view_layer.update()
        if any(who.coats for who in world.people.values()):
            dg = bpy.context.evaluated_depsgraph_get()
            for who in world.people.values():
                if who.coats: e = who.body.evaluated_get(dg).data; co = np.empty(len(e.vertices) * 3, "f4"); e.vertices.foreach_get("co", co); m = np.array(who.body.matrix_world); co = (co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]).astype("f8"); [c.lay(co) for c in who.coats]
            bpy.context.view_layer.update()
    for i, k in enumerate(KEYS): stage(k); pin(world, falls, k, i)
    for f in todo:
        key = f[1] if isinstance(f, tuple) else None; plate = f is None; f = f[2] if key is not None else wanted[0] if plate else f; frame_box = [0, 0, W, H] if plate or key is not None else box
        if alone: r.use_border = not plate and key is None; [setattr(o, "hide_render", plate) for o in live]
        stage(f); dg = bpy.context.evaluated_depsgraph_get(); heads = []
        for who in world.people.values():
            m = who.pose["head"] @ who.rest["head"].inverted()
            glint = V(job["lamp"]["from"]).normalized() * .004 + V((0, 0, .002)); heads.append({"glint": [list(who.tail(f"eye.{x}") + glint) for x in "LR"], "id": who.id, "index": who.body.pass_index, "head": [list(r) for r in m.inverted()], "marks": who.marks, "colours": {**who.own, **who.spec.get("colours", {})}, "strands": who.grown, "painted_skin": bool(who.spec.get("skin_art")), "eyes": [[list(who.pose[f"eye.{x}"] @ who.rest[f"eye.{x}"].inverted() @ who.balls[x]), list(who.spun(f"eye.{x}") @ V((0, -1, 0)))] for x in "LR"], **{k: who.spec[k] for k in ("hair", "beard", "brow", "brow_lift", "skin", "wrinkles", "iris") if k in who.spec}})
            if not plate: pts = seen(cam, [m @ p for p in who.skull()], job); mx, my = (v * (1 - 1 / job.get("over", 1)) / 2 for v in job["size"]); report.setdefault("heads", {}).setdefault(who.id, {})[str(f)] = [round(min(p[0] for p in pts) - mx), round(min(p[1] for p in pts) - my), round(max(p[0] for p in pts) - mx), round(max(p[1] for p in pts) - my)]      # where every head is in the finished picture
            for o in who.clothes:                                  # a bone that crosses the cloth means an arm or a leg went through it
                if o.name not in falls: continue
                sheet = BVHTree.FromPolygons([V(p) for p in falls[o.name][f].reshape(-1, 3)], [p.vertices[:] for p in o.data.polygons])
                for limb, names in (("arm", BONES["arm"][0] + BONES["arm"][1][:1]), ("leg", BONES["leg"][0] + BONES["leg"][1])):      # not the wrist, which leaves through the cuff
                    for x in "LR":
                        if any(sheet.ray_cast(who.head(f"{n}.{x}"), who.tail(f"{n}.{x}") - who.head(f"{n}.{x}"), who.long[f"{n}.{x}"])[0] is not None for n in names): report.setdefault("pierced", {}).setdefault(f"{o.name}|{'left' if x == 'L' else 'right'} {limb}", []).append(f)
            solid_mesh = who.body.evaluated_get(dg).data
            spots = {f"{who.id}.face": (who.head("eye.L") + who.head("eye.R")) / 2}
            for side in "LR":
                ids = who.hands[side]["verts"]; hand = np.array([solid_mesh.vertices[i].co[:] for i in ids]); spots[f"{who.id}.hand.{side}"] = V(hand.mean(0)); n = f"foot.{side}"
                ball = sum((who.rhead(f"toe{t}-1.{side}") for t in range(1, 6)), V((0, 0, 0))) / 5; ball.z = 0; spots[f"{who.id}.foot.{side}"] = who.head(n) + who.spun(n) @ (ball - who.rhead(n))
                h = blend(who.keys, f).get("hands", {}).get(side) or {}
                if "hold" in h:
                    pid = h["hold"]; tree = world.tree(pid); near = [tree.find_nearest(V(p)) for p in hand]; d = np.array([-n[3] if (V(p) - n[0]).dot(n[1]) < 0 else n[3] for p, n in zip(hand, near)]); g = who.grips[(side, pid)]
                    if "skin" not in g:                            # the patch of skin that touches, and the spot on the object it touches. They have to stay together
                        g["skin"] = np.nonzero(np.abs(d) < .004)[0]; g["spot"] = world.props[pid]["m"].inverted() @ V(hand[g["skin"]].mean(0) if len(g["skin"]) else hand.mean(0))
                    spots[f"{who.id}.grip.{side}"] = V(hand[g["skin"]].mean(0) if len(g["skin"]) else hand.mean(0)); spots[f"{pid}.grip.{side}"] = world.props[pid]["m"] @ g["spot"]
                    touch.setdefault(f"{who.id}.{side}.{pid}", {})[str(f)] = {"touching": int((np.abs(d) < .004).sum()), "deepest_mm": round(float(max(0, -d[who.hands[side]["digits"]].min())) * 1000, 1), "gap_mm": round(float(max(0, d.min())) * 1000, 1)}
            for n, p in zip(spots, seen(cam, spots.values(), job)): anchors.setdefault(n, {})[str(f)] = [round(x, 1) for x in p]
            (_, y0), (_, y1) = seen(cam, [who.head("head"), who.head("head") + V((0, 0, .5))], job); report.setdefault("body_px", {})[who.id] = max(200, round(abs(y0 - y1) * 3.5))      # how tall he'd be in the picture, standing
        for pid, p in world.props.items():
            for n in p["spec"].get("points", {}): anchors.setdefault(f"{pid}.{n}", {})[str(f)] = [round(x, 1) for x in seen(cam, [world.point(f"{pid}.{n}")], job)[0]]
        name = f"key{key}" if key is not None else "place" if plate else f"{f:04d}"; path = os.path.join(fast, name + ".exr"); s.render.filepath = path; bpy.ops.render.render(write_still=True)
        meta = {"frame": f, "size": job["size"], "crop": frame_box, "scale": job.get("scale", 2), "people": heads, "look": job["look"], "out": os.path.join(job["out"], name + ".png"), "things": {100 + i: p["spec"]["colours"] for i, p in enumerate(world.props.values()) if p["spec"].get("colours")}, "set": [100 + i for i, p in enumerate(world.props.values()) if p["spec"].get("set")]}
        if cinema:
            tall = job["size"][1] > job["size"][0]; focal = cam.data.lens / (cam.data.sensor_height if tall else cam.data.sensor_width) * max(job["size"]); mid = next((w.head("spine01") for w in world.people.values()), V(world.point(job["camera"]["keys"][0]["at"]))); to = V(job["look"].get("rim", {}).get("from", job["lamp"]["from"])).normalized(); (ax, ay), (bx, by) = seen(cam, [mid, mid + to * .15], job)
            lamps = []
            for l in job.get("lamps", []): l = {**l, **{k: v for k, v in blend(l["keys"], f).items() if k != "f"}} if "keys" in l else dict(l); l["at"] = list(V(world.point(l["at"]))); lamps.append(l)
            for n, l in enumerate(lamps): anchors.setdefault(f"lamp{n}", {})[str(f)] = [round(x, 1) for x in seen(cam, [l["at"]], job)[0]]
            for h, w in zip(heads, world.people.values()): h["weave"] = w.spec.get("weave", {})
            view = blend(job["camera"]["keys"], f); meta.update(eye=list(cam.location), focal=focal, focus=(V(world.point(view.get("focus", view["at"]))) - cam.location).length, rim_screen=[bx - ax, by - ay], lamp=list(V(job["lamp"]["from"]).normalized()), lamps=lamps, worn=[100 + i for i, p in enumerate(world.props.values()) if "on" in p["spec"]], aim=list(cam.matrix_world.to_3x3() @ V((0, 0, -1))))
            if job.get("effects"): meta["effects"] = [dict(e, thing=100 + list(world.props).index(e["thing"])) for e in job["effects"]]
            if job.get("keys"): meta["keys"] = [{"f": k["f"], "paint": k.get("paint")} for k in job["keys"]]; meta["lead"] = job.get("lead")
            if key is not None: meta["key"] = key
            seen_from[name] = {"eye": [round(x, 4) for x in cam.location], "aim": [round(x, 5) for x in meta["aim"]], "focal": round(focal, 2)}
        meta["basis"] = [list(cam.matrix_world.to_3x3() @ V(v)) for v in ((1, 0, 0), (0, 1, 0), (0, 0, -1))]; note = os.path.join(fast, name + ".json"); json.dump(meta, open(note, "w")); drawings += [name + ".png"] * (not plate and key is None)
        if cinema:
            painter.stdin.write(f"{path}\t{note}\n"); painter.stdin.flush()
            while not job.get("keep_raw") and len([n for n in os.listdir(fast) if n.endswith(".exr")]) > 2 and painter.poll() is None: time.sleep(.05)
            if painter.poll() is not None: sys.exit("paint.py stopped")
            continue
        while len([p for p in running if p.poll() is None]) >= max(1, (os.cpu_count() or 2) - 1): time.sleep(.05)
        running.append(subprocess.Popen([job["python"], os.path.join(here, "ink.py"), path, path[:-4] + ".json"] + ["--keep"] * bool(job.get("keep_raw"))))
    if painter:
        painter.stdin.close()
        if painter.wait(): sys.exit("paint.py stopped")
        json.dump(seen_from, open(os.path.join(job["out"], "camera.json"), "w"))
        if fast != raw:
            for n in os.listdir(fast): os.remove(os.path.join(fast, n))
            os.rmdir(fast)
    bad = [p for p in running if p.wait()]
    if bad: sys.exit(f"{len(bad)} drawings failed in ink.py")
    report.update(blender=bpy.app.version_string, mpfb=tools["version"], packs=tools["packs"], ready=sum(n.endswith(".mhclo") for _, _, names in os.walk(tools["packs"]) for n in names), touch=touch, box=[round(v / job.get("scale", 2)) for v in box], place="place.png" if alone else None, seconds=round(time.time() - started), drawings=drawings, on=job.get("on", 2), length=length)
    json.dump(anchors, open(os.path.join(job["out"], "anchors.json"), "w")); json.dump(report, open(os.path.join(job["out"], "report.json"), "w"), indent=1)
    if job.get("blend"): bpy.ops.wm.save_as_mainfile(filepath=os.path.join(job["out"], "scene.blend"))
    print(f"{len(drawings)} drawings in {time.time() - started:.0f} s")


if __name__ == "__main__":
    code = 0
    try:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        take(json.load(open(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else sys.argv[1], encoding="utf-8")))
    except SystemExit as err: code = 3; print(err)
    except BaseException: code = 3; traceback.print_exc(file=sys.stdout)
    sys.stdout.flush(); sys.stderr.flush(); os._exit(code)         # everything is saved by now, and Blender 4.5 can hang while it closes
