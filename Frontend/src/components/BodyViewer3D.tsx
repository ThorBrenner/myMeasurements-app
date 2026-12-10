import { useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { User } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  buildMannequin,
  REQUIRED_FIELDS,
  ringPoint,
  triangulate,
  type Mannequin,
  type MannequinInput,
  type Marker,
} from "@/lib/mannequin";
import { MEASUREMENTS, type MeasurementData } from "@/lib/measurements";

const BODY_COLOR = 0xaab4ee;
const MARKER_COLOR = 0x6b72a8;
const SELECTED_COLOR = 0xdc2626;
const VIEWS = { Front: 0, Side: Math.PI / 2, Back: Math.PI } as const;

/** Handles to the live scene, used by the buttons and the selection. */
interface Scene {
  markers: Map<string, THREE.Mesh>;
  look: (angle: number) => void;
  redraw: () => void;
}

const markerPoints = (marker: Marker): THREE.Vector3[] =>
  (marker.kind === "line"
    ? marker.points
    : Array.from({ length: 64 }, (_, i) => ringPoint(marker.ring, (i / 64) * 2 * Math.PI, 0.35))
  ).map((p) => new THREE.Vector3(...p));

/** Markers are thin tubes, because WebGL ignores line widths. */
const markerGeometry = (marker: Marker): THREE.TubeGeometry => {
  const points = markerPoints(marker);
  const curve =
    marker.kind === "line"
      ? new THREE.LineCurve3(points[0], points[1])
      : new THREE.CatmullRomCurve3(points, true);
  return new THREE.TubeGeometry(curve, 96, 0.4, 8, marker.kind === "ring");
};

/**
 * Create the WebGL scene inside `container`.
 * @returns The scene handles and a function that releases every resource.
 */
function mountScene(
  container: HTMLDivElement,
  mannequin: Mannequin,
  onPick: (field: string) => void,
): Scene & { dispose: () => void } {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  container.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.add(new THREE.HemisphereLight(0xffffff, 0x777788, 2.2));
  const sun = new THREE.DirectionalLight(0xffffff, 1.4);
  sun.position.set(100, 200, 200);
  scene.add(sun);

  const target = new THREE.Vector3(0, mannequin.height / 2, 0);
  const distance = mannequin.height * 1.75;
  const camera = new THREE.PerspectiveCamera(35, 1, 1, 2000);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.target.copy(target);
  controls.enablePan = false;
  controls.minDistance = mannequin.height * 0.5;
  controls.maxDistance = mannequin.height * 3;

  const bodyMaterial = new THREE.MeshStandardMaterial({ color: BODY_COLOR, roughness: 0.85 });
  const parts = mannequin.tubes.map((tube) => {
    const { positions, indices } = triangulate(tube);
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
    geometry.setIndex(indices);
    geometry.computeVertexNormals();
    const mesh = new THREE.Mesh(geometry, bodyMaterial);
    scene.add(mesh);
    return mesh;
  });

  const markers = new Map<string, THREE.Mesh>();
  for (const marker of mannequin.markers) {
    const mesh = new THREE.Mesh(
      markerGeometry(marker),
      new THREE.MeshBasicMaterial({ color: MARKER_COLOR }),
    );
    // Lines only appear when selected; rings are always visible.
    mesh.visible = marker.kind === "ring";
    mesh.userData.kind = marker.kind;
    markers.set(marker.field, mesh);
    scene.add(mesh);
  }

  const draw = () => renderer.render(scene, camera);
  const look = (angle: number) => {
    camera.position.set(Math.sin(angle) * distance, target.y, Math.cos(angle) * distance);
    controls.update();
    draw();
  };
  const resize = () => {
    const { clientWidth: width, clientHeight: height } = container;
    renderer.setSize(width, height);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    draw();
  };
  // The scene is static, so it is drawn only when something changes.
  controls.addEventListener("change", draw);
  const observer = new ResizeObserver(resize);
  observer.observe(container);

  // A click without dragging selects the nearest measured section.
  let pressedAt: [number, number] = [0, 0];
  const raycaster = new THREE.Raycaster();
  const onDown = (event: PointerEvent) => {
    pressedAt = [event.clientX, event.clientY];
  };
  const onUp = (event: PointerEvent) => {
    if (Math.hypot(event.clientX - pressedAt[0], event.clientY - pressedAt[1]) > 5) return;
    const box = renderer.domElement.getBoundingClientRect();
    const pointer = new THREE.Vector2(
      ((event.clientX - box.left) / box.width) * 2 - 1,
      -((event.clientY - box.top) / box.height) * 2 + 1,
    );
    raycaster.setFromCamera(pointer, camera);
    const hit = raycaster.intersectObjects(parts)[0];
    if (!hit) return;
    let best: { field: string; distance: number } | undefined;
    for (const marker of mannequin.markers) {
      if (marker.kind !== "ring") continue;
      const away = hit.point.distanceTo(new THREE.Vector3(...marker.ring.center));
      // Limb markers exist on the left only; mirror them for the right side.
      const mirrored = hit.point
        .clone()
        .setX(-hit.point.x)
        .distanceTo(new THREE.Vector3(...marker.ring.center));
      const nearest = Math.min(away, mirrored);
      if (!best || nearest < best.distance) best = { field: marker.field, distance: nearest };
    }
    if (best) onPick(best.field);
  };
  renderer.domElement.addEventListener("pointerdown", onDown);
  renderer.domElement.addEventListener("pointerup", onUp);

  resize();
  look(VIEWS.Front);

  const dispose = () => {
    observer.disconnect();
    controls.dispose();
    scene.traverse((object) => {
      if (object instanceof THREE.Mesh) {
        object.geometry.dispose();
        (object.material as THREE.Material).dispose();
      }
    });
    renderer.dispose();
    renderer.domElement.remove();
  };

  return { markers, look, redraw: draw, dispose };
}

/**
 * Interactive mannequin of one analysis, with each measurement highlighted on
 * the body when chosen.
 */
export const BodyViewer3D = ({ data }: { data: MeasurementData }) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const sceneRef = useRef<Scene | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [unsupported, setUnsupported] = useState(false);

  const values = useMemo(
    () => Object.fromEntries(data.items.map((item) => [item.field, item.value])),
    [data],
  );
  const missing = REQUIRED_FIELDS.filter((field) => !(field in values));
  const mannequin = useMemo(
    () => (missing.length === 0 ? buildMannequin(values as MannequinInput) : null),
    [values, missing.length],
  );

  useEffect(() => {
    if (!mannequin || !containerRef.current) return;
    try {
      const scene = mountScene(containerRef.current, mannequin, setSelected);
      sceneRef.current = scene;
      return () => {
        sceneRef.current = null;
        scene.dispose();
      };
    } catch (error) {
      console.error(error);
      setUnsupported(true);
    }
  }, [mannequin]);

  useEffect(() => {
    const scene = sceneRef.current;
    if (!scene) return;
    for (const [field, mesh] of scene.markers) {
      const isSelected = field === selected;
      mesh.visible = isSelected || mesh.userData.kind === "ring";
      (mesh.material as THREE.MeshBasicMaterial).color.set(
        isSelected ? SELECTED_COLOR : MARKER_COLOR,
      );
    }
    scene.redraw();
  }, [selected, mannequin]);

  const chosen = data.items.find((item) => item.field === selected);

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center">
          <User className="mr-2 h-5 w-5" />
          3D Body Model
        </CardTitle>
        <CardDescription>
          A mannequin shaped by your measurements. Head, hands, feet and the depth of the body are
          approximations, so it is not a likeness of you.
        </CardDescription>
      </CardHeader>
      <CardContent>
        {!mannequin ? (
          <p className="text-gray-500 text-center py-8">
            The model needs every measurement. Missing:{" "}
            {MEASUREMENTS.filter((m) => (missing as string[]).includes(m.field))
              .map((m) => m.label)
              .join(", ")}
            .
          </p>
        ) : unsupported ? (
          <p className="text-gray-500 text-center py-8">This browser cannot display 3D graphics.</p>
        ) : (
          <div className="grid lg:grid-cols-[1fr_16rem] gap-6">
            <div>
              <div
                ref={containerRef}
                role="img"
                aria-label="3D mannequin; use the list of measurements to highlight each one"
                className="h-[32rem] rounded-lg bg-gradient-to-br from-gray-100 to-gray-200 touch-none cursor-grab"
              />
              <div className="flex flex-wrap items-center gap-2 mt-3">
                {Object.entries(VIEWS).map(([name, angle]) => (
                  <Button
                    key={name}
                    variant="outline"
                    size="sm"
                    onClick={() => sceneRef.current?.look(angle)}
                  >
                    {name}
                  </Button>
                ))}
                <span className="text-sm text-gray-500">Drag to rotate, scroll to zoom.</span>
              </div>
              {mannequin.warnings.map((warning) => (
                <p key={warning} className="mt-2 text-sm text-amber-700">
                  {warning}
                </p>
              ))}
            </div>
            <div>
              <p className="text-lg font-semibold mb-3" aria-live="polite">
                {chosen
                  ? `${chosen.label}: ${chosen.value} ${chosen.unit}`
                  : "Choose a measurement"}
              </p>
              <div className="flex flex-wrap lg:flex-col gap-1">
                {data.items
                  .filter((item) => mannequin.markers.some((m) => m.field === item.field))
                  .map((item) => (
                    <Button
                      key={item.field}
                      variant={item.field === selected ? "default" : "ghost"}
                      size="sm"
                      className="justify-between gap-3"
                      aria-pressed={item.field === selected}
                      onClick={() => setSelected(item.field)}
                    >
                      <span>{item.label}</span>
                      <span>
                        {item.value} {item.unit}
                      </span>
                    </Button>
                  ))}
              </div>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
};
