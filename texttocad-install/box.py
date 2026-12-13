import build123d as bd

part = bd.Box(30, 20, 10) - bd.Cylinder(5, 20)
bd.export_step(part, "box.step")
print("built ok:", part.volume)
