/**
 * Jumeau numérique 3D du chantier (three.js via @react-three/fiber).
 * Le bâtiment, la grue, les échafaudages, les trémies et les garde-corps sont construits
 * à partir des données du chantier ; chaque point de contrôle est une épingle cliquable.
 * Repère : x = est, y (données) = nord → -Z en 3D, z (données) = hauteur → Y en 3D.
 */
import { Html, OrbitControls, RoundedBox } from "@react-three/drei";
import { Canvas, useFrame } from "@react-three/fiber";
import { useMemo, useRef } from "react";
import * as THREE from "three";
import type { Device, Point, SiteDetail, Status } from "../lib/api";
import { STATUS, riskLevel } from "../lib/status";

const FLOOR_H = 3;
const CONCRETE = "#c9c5bd";
const CONCRETE_DARK = "#a9a49a";
const BRICK = "#c98b67";
const STEEL = "#f5a700";

const P = (x: number, y: number, z = 0): [number, number, number] => [x, z, -y];

function Ground({ site }: { site: SiteDetail }) {
  const b = site.building;
  const shape = useMemo(() => {
    const s = new THREE.Shape();
    s.moveTo(-70, -60); s.lineTo(110, -60); s.lineTo(110, 80); s.lineTo(-70, 80); s.lineTo(-70, -60);
    if (b.pit) {
      const h = new THREE.Path();
      h.moveTo(b.x, b.y); h.lineTo(b.x + b.w, b.y); h.lineTo(b.x + b.w, b.y + b.d); h.lineTo(b.x, b.y + b.d); h.lineTo(b.x, b.y);
      s.holes.push(h);
    }
    return s;
  }, [b]);
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <shapeGeometry args={[shape]} />
        <meshStandardMaterial color="#d8cfbd" roughness={1} />
      </mesh>
      {/* Route devant le chantier */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[20, 0.02, -42]} receiveShadow>
        <planeGeometry args={[180, 12]} />
        <meshStandardMaterial color="#5d6168" roughness={0.95} />
      </mesh>
      {[-50, -30, -10, 10, 30, 50, 70, 90].map((x) => (
        <mesh key={x} rotation={[-Math.PI / 2, 0, 0]} position={[x, 0.04, -42]}>
          <planeGeometry args={[6, 0.4]} />
          <meshStandardMaterial color="#f1f1ee" />
        </mesh>
      ))}
      {b.pit && <Pit site={site} />}
    </group>
  );
}

function Pit({ site }: { site: SiteDetail }) {
  const b = site.building;
  const depth = b.pit ?? 6;
  const cx = b.x + b.w / 2;
  const cy = b.y + b.d / 2;
  return (
    <group>
      <mesh position={P(cx, cy, -depth)} rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <planeGeometry args={[b.w, b.d]} />
        <meshStandardMaterial color="#9c8466" roughness={1} />
      </mesh>
      {/* Parois de la fouille (talus) */}
      {[
        { p: P(cx, b.y, -depth / 2), s: [b.w, depth, 0.4] },
        { p: P(cx, b.y + b.d, -depth / 2), s: [b.w, depth, 0.4] },
        { p: P(b.x, cy, -depth / 2), s: [0.4, depth, b.d] },
        { p: P(b.x + b.w, cy, -depth / 2), s: [0.4, depth, b.d] },
      ].map((w, i) => (
        <mesh key={i} position={w.p} castShadow receiveShadow>
          <boxGeometry args={w.s as [number, number, number]} />
          <meshStandardMaterial color={i === 1 ? "#8a6f50" : "#a88d6b"} roughness={1} />
        </mesh>
      ))}
      {/* Semelles et premiers poteaux en fond de fouille */}
      {Array.from({ length: 6 }).map((_, i) =>
        Array.from({ length: 4 }).map((__, j) => (
          <mesh key={`${i}-${j}`} position={P(b.x + 4 + i * 5.2, b.y + 3 + j * 5.2, -depth + 1)} castShadow>
            <boxGeometry args={[0.5, 2, 0.5]} />
            <meshStandardMaterial color={CONCRETE} />
          </mesh>
        )),
      )}
      {/* Rampe d'accès */}
      <mesh position={P(b.x + b.w + 6, b.y + b.d - 4, -depth / 2)} rotation={[0, 0, Math.atan2(depth, 16)]} receiveShadow>
        <boxGeometry args={[17, 0.4, 5]} />
        <meshStandardMaterial color="#b9a587" roughness={1} />
      </mesh>
      <Excavator at={P(b.x + b.w / 2 + 6, b.y + 6, -depth)} />
    </group>
  );
}

function Fence({ minX, minY, maxX, maxY }: { minX: number; minY: number; maxX: number; maxY: number }) {
  const segs: { p: [number, number, number]; len: number; rot: number }[] = [
    { p: P((minX + maxX) / 2, minY, 1), len: maxX - minX, rot: 0 },
    { p: P((minX + maxX) / 2, maxY, 1), len: maxX - minX, rot: 0 },
    { p: P(minX, (minY + maxY) / 2, 1), len: maxY - minY, rot: Math.PI / 2 },
    { p: P(maxX, (minY + maxY) / 2, 1), len: maxY - minY, rot: Math.PI / 2 },
  ];
  return (
    <group>
      {segs.map((s, i) => (
        <mesh key={i} position={s.p} rotation={[0, s.rot, 0]}>
          <boxGeometry args={[s.len, 2, 0.08]} />
          <meshStandardMaterial color="#e9eef5" transparent opacity={0.55} />
        </mesh>
      ))}
    </group>
  );
}

function ZoneOverlays({ site }: { site: SiteDetail }) {
  return (
    <group>
      {site.zones.map((z) => {
        const [x0, y0, x1, y1] = z.rect;
        const c = riskLevel(z.score).color;
        return (
          <mesh key={z.id} rotation={[-Math.PI / 2, 0, 0]} position={P((x0 + x1) / 2, (y0 + y1) / 2, 0.06)}>
            <planeGeometry args={[x1 - x0, y1 - y0]} />
            <meshBasicMaterial color={c} transparent opacity={z.score == null ? 0.05 : 0.14} depthWrite={false} />
          </mesh>
        );
      })}
    </group>
  );
}

function Building({ site, points }: { site: SiteDetail; points: Point[] }) {
  const b = site.building;
  if (b.pit) return null;
  const cols: [number, number][] = [];
  for (let x = b.x; x <= b.x + b.w + 0.01; x += 5) for (let y = b.y; y <= b.y + b.d + 0.01; y += 4) cols.push([x, y]);
  const tremies = points.filter((p) => p.kind === "tremie");
  const openEdges = points.filter((p) => p.kind === "rive" && p.status !== "securise");
  return (
    <group>
      {Array.from({ length: b.built + 1 }).map((_, f) => (
        <group key={f}>
          {/* Dalle */}
          <mesh position={P(b.x + b.w / 2, b.y + b.d / 2, f * FLOOR_H)} castShadow receiveShadow>
            <boxGeometry args={[b.w + 0.6, 0.32, b.d + 0.6]} />
            <meshStandardMaterial color={f === 0 ? CONCRETE_DARK : CONCRETE} roughness={0.92} />
          </mesh>
          {/* Trémies : trou sombre, couvercle jaune si sécurisé */}
          {tremies.filter((t) => t.floor === f).map((t) => (
            <mesh key={t.n} position={P(t.x, t.y, f * FLOOR_H + 0.17)} rotation={[-Math.PI / 2, 0, 0]}>
              <planeGeometry args={[2.2, 2.2]} />
              <meshStandardMaterial color={t.status === "securise" ? "#f5c400" : "#1c1d20"} />
            </mesh>
          ))}
          {/* Poteaux jusqu'à l'étage suivant */}
          {f < b.built && cols.map(([x, y], i) => (
            <mesh key={i} position={P(x, y, f * FLOOR_H + FLOOR_H / 2)} castShadow>
              <boxGeometry args={[0.4, FLOOR_H, 0.4]} />
              <meshStandardMaterial color={CONCRETE} roughness={0.9} />
            </mesh>
          ))}
          {/* Murs en briques sur les premiers niveaux */}
          {f >= 1 && f <= 2 && (
            <group>
              <mesh position={P(b.x + b.w / 2, b.y + b.d, f * FLOOR_H + 1.5)} castShadow>
                <boxGeometry args={[b.w, 2.7, 0.25]} />
                <meshStandardMaterial color={BRICK} roughness={1} />
              </mesh>
              <mesh position={P(b.x, b.y + b.d / 2, f * FLOOR_H + 1.5)} castShadow>
                <boxGeometry args={[0.25, 2.7, b.d]} />
                <meshStandardMaterial color={BRICK} roughness={1} />
              </mesh>
            </group>
          )}
          {/* Garde-corps en rive, sauf là où les points signalent un bord ouvert */}
          {f >= 1 && <Guardrails site={site} floor={f} open={openEdges.filter((o) => o.floor === f)} />}
        </group>
      ))}
      {/* Noyau béton (escalier / ascenseur) */}
      <mesh position={P(b.x + 6, b.y + 6, (b.built * FLOOR_H) / 2)} castShadow>
        <boxGeometry args={[4, b.built * FLOOR_H + 1.5, 4]} />
        <meshStandardMaterial color="#bdb8ae" roughness={0.9} />
      </mesh>
      {/* Aciers en attente au dernier niveau */}
      {cols.filter((_, i) => i % 2 === 0).map(([x, y], i) => (
        <mesh key={i} position={P(x, y, b.built * FLOOR_H + 0.9)}>
          <cylinderGeometry args={[0.04, 0.04, 1.6, 4]} />
          <meshStandardMaterial color="#6d4b35" />
        </mesh>
      ))}
      <Scaffold site={site} />
    </group>
  );
}

function Guardrails({ site, floor, open }: { site: SiteDetail; floor: number; open: Point[] }) {
  const b = site.building;
  const h = floor * FLOOR_H;
  const isOpen = (side: "S" | "N" | "E" | "W") =>
    open.some((o) => (side === "E" && o.x >= b.x + b.w - 1) || (side === "N" && o.y >= b.y + b.d - 1) ||
      (side === "W" && o.x <= b.x + 1) || (side === "S" && o.y <= b.y + 1));
  const rails: { side: "S" | "N" | "E" | "W"; p: [number, number, number]; s: [number, number, number] }[] = [
    { side: "S", p: P(b.x + b.w / 2, b.y - 0.3, h + 1), s: [b.w + 0.6, 0.06, 0.06] },
    { side: "N", p: P(b.x + b.w / 2, b.y + b.d + 0.3, h + 1), s: [b.w + 0.6, 0.06, 0.06] },
    { side: "W", p: P(b.x - 0.3, b.y + b.d / 2, h + 1), s: [0.06, 0.06, b.d + 0.6] },
    { side: "E", p: P(b.x + b.w + 0.3, b.y + b.d / 2, h + 1), s: [0.06, 0.06, b.d + 0.6] },
  ];
  return (
    <group>
      {rails.map((r) =>
        isOpen(r.side) ? (
          <mesh key={r.side} position={[r.p[0], h + 0.25, r.p[2]]}>
            <boxGeometry args={[r.s[0], 0.12, r.s[2]]} />
            <meshStandardMaterial color="#d92d20" emissive="#d92d20" emissiveIntensity={0.5} />
          </mesh>
        ) : (
          <group key={r.side}>
            <mesh position={r.p}><boxGeometry args={r.s} /><meshStandardMaterial color={STEEL} /></mesh>
            <mesh position={[r.p[0], h + 0.55, r.p[2]]}><boxGeometry args={r.s} /><meshStandardMaterial color={STEEL} /></mesh>
          </group>
        ),
      )}
    </group>
  );
}

function Scaffold({ site }: { site: SiteDetail }) {
  const b = site.building;
  const levels = Math.min(4, b.built);
  const xs: number[] = [];
  for (let x = b.x; x <= b.x + b.w; x += 2.5) xs.push(x);
  return (
    <group>
      {xs.map((x) =>
        [-1.2, -2.4].map((dy) => (
          <mesh key={`${x}${dy}`} position={P(x, b.y + dy, (levels * FLOOR_H) / 2)}>
            <cylinderGeometry args={[0.05, 0.05, levels * FLOOR_H, 6]} />
            <meshStandardMaterial color="#8a939f" metalness={0.6} roughness={0.4} />
          </mesh>
        )),
      )}
      {Array.from({ length: levels }).map((_, l) => (
        <group key={l}>
          <mesh position={P(b.x + b.w / 2, b.y - 1.8, (l + 1) * FLOOR_H - 0.6)} castShadow>
            <boxGeometry args={[b.w, 0.08, 1.2]} />
            <meshStandardMaterial color="#b8864f" roughness={1} />
          </mesh>
          <mesh position={P(b.x + b.w / 2, b.y - 2.4, (l + 1) * FLOOR_H + 0.4)}>
            <boxGeometry args={[b.w, 0.05, 0.05]} />
            <meshStandardMaterial color="#8a939f" />
          </mesh>
        </group>
      ))}
    </group>
  );
}

function Crane({ crane }: { crane: NonNullable<SiteDetail["crane"]> }) {
  const jibRef = useRef<THREE.Group>(null);
  useFrame((_, dt) => { if (jibRef.current) jibRef.current.rotation.y += dt * 0.04; });
  const segs = Math.floor(crane.h / 2.5);
  return (
    <group position={P(crane.x, crane.y)}>
      <mesh position={[0, 0.5, 0]} castShadow><boxGeometry args={[4, 1, 4]} /><meshStandardMaterial color="#8d9097" /></mesh>
      {/* Mât en treillis */}
      {[[-0.8, -0.8], [0.8, -0.8], [-0.8, 0.8], [0.8, 0.8]].map(([dx, dz], i) => (
        <mesh key={i} position={[dx, crane.h / 2, dz]} castShadow>
          <boxGeometry args={[0.18, crane.h, 0.18]} />
          <meshStandardMaterial color={STEEL} metalness={0.3} roughness={0.5} />
        </mesh>
      ))}
      {Array.from({ length: segs }).map((_, i) => (
        <group key={i} position={[0, i * 2.5 + 1.25, 0]}>
          <mesh rotation={[0, 0, Math.PI / 4]} position={[0, 0, 0.8]}><boxGeometry args={[2.2, 0.08, 0.08]} /><meshStandardMaterial color={STEEL} /></mesh>
          <mesh rotation={[Math.PI / 4, 0, 0]} position={[0.8, 0, 0]}><boxGeometry args={[0.08, 0.08, 2.2]} /><meshStandardMaterial color={STEEL} /></mesh>
        </group>
      ))}
      <group ref={jibRef} position={[0, crane.h, 0]} rotation={[0, THREE.MathUtils.degToRad(crane.angle), 0]}>
        <mesh position={[0, 1, 0]}><boxGeometry args={[2.2, 2, 2.2]} /><meshStandardMaterial color="#e9edf2" /></mesh>
        <mesh position={[crane.jib / 2, 1.2, 0]} castShadow><boxGeometry args={[crane.jib, 0.9, 0.9]} /><meshStandardMaterial color={STEEL} /></mesh>
        <mesh position={[-6, 1.2, 0]}><boxGeometry args={[12, 0.9, 1.2]} /><meshStandardMaterial color={STEEL} /></mesh>
        <mesh position={[-10.5, 0.4, 0]} castShadow><boxGeometry args={[2.5, 2.2, 2]} /><meshStandardMaterial color="#7c8088" /></mesh>
        <mesh position={[0, 5, 0]}><boxGeometry args={[0.3, 8, 0.3]} /><meshStandardMaterial color={STEEL} /></mesh>
        {/* Chariot, câble et charge */}
        <group position={[crane.jib * 0.55, 0, 0]}>
          <mesh position={[0, 0.6, 0]}><boxGeometry args={[1.2, 0.4, 1.2]} /><meshStandardMaterial color="#3d4452" /></mesh>
          <mesh position={[0, -crane.h * 0.33, 0]}><cylinderGeometry args={[0.03, 0.03, crane.h * 0.66, 4]} /><meshStandardMaterial color="#222" /></mesh>
          <mesh position={[0, -crane.h * 0.66 - 0.6, 0]} castShadow><boxGeometry args={[2.4, 1.2, 1.6]} /><meshStandardMaterial color="#b98a55" /></mesh>
        </group>
      </group>
    </group>
  );
}

function Truck({ at, rot = 0 }: { at: [number, number, number]; rot?: number }) {
  return (
    <group position={at} rotation={[0, rot, 0]}>
      <RoundedBox args={[2.6, 2.4, 2.4]} position={[3.4, 1.5, 0]} radius={0.2} castShadow><meshStandardMaterial color="#e30613" /></RoundedBox>
      <mesh position={[-0.8, 1.6, 0]} castShadow><boxGeometry args={[6, 2.2, 2.4]} /><meshStandardMaterial color="#dfe3ea" /></mesh>
      {[-2.6, 0.6, 3.6].map((x) => [-1.25, 1.25].map((z) => (
        <mesh key={`${x}${z}`} position={[x, 0.5, z]} rotation={[Math.PI / 2, 0, 0]}>
          <cylinderGeometry args={[0.5, 0.5, 0.4, 12]} /><meshStandardMaterial color="#222" />
        </mesh>
      )))}
    </group>
  );
}

function Excavator({ at }: { at: [number, number, number] }) {
  return (
    <group position={at}>
      <mesh position={[0, 0.5, 0]} castShadow><boxGeometry args={[4, 1, 3]} /><meshStandardMaterial color="#3d4452" /></mesh>
      <RoundedBox args={[3, 1.8, 2.6]} position={[0, 1.9, 0]} radius={0.2} castShadow><meshStandardMaterial color="#f5a700" /></RoundedBox>
      <mesh position={[2.8, 3, 0]} rotation={[0, 0, -0.6]} castShadow><boxGeometry args={[4.5, 0.5, 0.5]} /><meshStandardMaterial color="#f5a700" /></mesh>
      <mesh position={[4.6, 1.4, 0]} rotation={[0, 0, 0.5]} castShadow><boxGeometry args={[2.5, 0.4, 0.4]} /><meshStandardMaterial color="#f5a700" /></mesh>
    </group>
  );
}

function Materials({ site }: { site: SiteDetail }) {
  const b = site.building;
  return (
    <group>
      {[0, 1, 2, 3].map((i) => (
        <mesh key={i} position={P(b.x + 4 + i * 3, b.y + b.d + 7, 0.6)} castShadow>
          <boxGeometry args={[2.2, 1.2, 1.4]} /><meshStandardMaterial color={i % 2 ? "#b9b3a8" : "#c8a27a"} />
        </mesh>
      ))}
      {[0, 1, 2].map((i) => (
        <mesh key={i} position={P(b.x + 20 + i * 0.5, b.y + b.d + 8, 0.25)} rotation={[0, 0, Math.PI / 2]}>
          <cylinderGeometry args={[0.25, 0.25, 9, 6]} /><meshStandardMaterial color="#6d4b35" />
        </mesh>
      ))}
    </group>
  );
}

function Worker({ at, helmet = true }: { at: [number, number, number]; helmet?: boolean }) {
  return (
    <group position={at}>
      <mesh position={[0, 0.45, 0]}><capsuleGeometry args={[0.22, 0.5, 4, 8]} /><meshStandardMaterial color="#1f3d6e" /></mesh>
      <mesh position={[0, 1.05, 0]}><capsuleGeometry args={[0.26, 0.35, 4, 8]} /><meshStandardMaterial color="#f2c200" /></mesh>
      <mesh position={[0, 1.55, 0]}><sphereGeometry args={[0.17, 12, 12]} /><meshStandardMaterial color="#9a6b4f" /></mesh>
      {helmet && <mesh position={[0, 1.68, 0]}><sphereGeometry args={[0.2, 12, 8, 0, Math.PI * 2, 0, Math.PI / 2]} /><meshStandardMaterial color="#ffffff" /></mesh>}
    </group>
  );
}

const KIND_ICON: Record<string, string> = {
  tremie: "▢", rive: "⚠", echafaudage: "▤", levage: "⇣", electricite: "ϟ", epi: "⛑", circulation: "⇄", fouille: "▼",
};

function Pin({ p, selected, onClick }: { p: Point; selected: boolean; onClick: () => void }) {
  const c = STATUS[p.status].color;
  return (
    <Html position={P(p.x, p.y, p.z + 2.2)} center zIndexRange={[20, 0]} style={{ pointerEvents: "auto" }}>
      <button onClick={(e) => { e.stopPropagation(); onClick(); }} onPointerDown={(e) => e.stopPropagation()}
        className="group relative -translate-y-1/2" title={p.label}>
        {(p.status === "danger" || selected) && <span className="pulse-ring absolute inset-0 rounded-full" style={{ background: c + "66" }} />}
        <svg width={selected ? 46 : 36} height={selected ? 56 : 44} viewBox="0 0 36 44" className="drop-shadow-md transition-all">
          <path d="M18 43c-1-4-16-14-16-26a16 16 0 1 1 32 0c0 12-15 22-16 26z" fill={c} stroke="white" strokeWidth="2.5" />
          <circle cx="18" cy="17" r="9" fill="white" />
          <text x="18" y="21.5" textAnchor="middle" fontSize="12" fontWeight="700" fill={c}>{p.n}</text>
        </svg>
        <span className="pointer-events-none absolute left-1/2 top-full mt-0.5 hidden -translate-x-1/2 whitespace-nowrap rounded-md bg-night-900/90 px-2 py-0.5 text-[11px] font-semibold text-white group-hover:block">
          {KIND_ICON[p.kind] ?? "•"} {p.title}
        </span>
      </button>
    </Html>
  );
}

function DeviceMarker({ d }: { d: Device }) {
  const icon = d.type === "camera" ? "📹" : d.type === "drone" ? "🛸" : d.type === "wind" ? "🌬️" : "📱";
  const z = d.type === "drone" ? 24 : d.type === "camera" || d.type === "wind" ? 6 : 1.8;
  return (
    <Html position={P(d.pos[0], d.pos[1], z)} center zIndexRange={[10, 0]}>
      <div className="flex items-center gap-1 rounded-full border border-white/70 bg-white/90 px-1.5 py-0.5 text-[11px] font-semibold text-night-800 shadow" title={d.label}>
        <span>{icon}</span>
        <span className={d.online ? "text-emerald-600" : "text-slate-400"}>●</span>
      </div>
    </Html>
  );
}

function Drone({ d }: { d: Device }) {
  const ref = useRef<THREE.Group>(null);
  useFrame(({ clock }) => {
    if (!ref.current) return;
    const t = clock.getElapsedTime() * 0.25;
    ref.current.position.set(d.pos[0] + Math.cos(t) * 14, 22 + Math.sin(t * 2) * 0.6, -(d.pos[1] + Math.sin(t) * 10));
  });
  return (
    <group ref={ref}>
      <mesh><boxGeometry args={[0.9, 0.25, 0.9]} /><meshStandardMaterial color="#2b2f36" /></mesh>
      {[[-0.7, -0.7], [0.7, -0.7], [-0.7, 0.7], [0.7, 0.7]].map(([x, z], i) => (
        <mesh key={i} position={[x, 0.15, z]}><cylinderGeometry args={[0.35, 0.35, 0.03, 16]} /><meshStandardMaterial color="#9aa4b4" transparent opacity={0.7} /></mesh>
      ))}
    </group>
  );
}

export default function SiteTwin3D({ site, points, devices, filter, selected, onSelect, topView }: {
  site: SiteDetail; points: Point[]; devices: Device[]; filter: Set<Status>; selected: number | null;
  onSelect: (n: number | null) => void; topView: boolean;
}) {
  const b = site.building;
  const cx = b.x + b.w / 2 + 6;
  const cy = b.y + b.d / 2 + 4;
  const zs = site.zones.map((z) => z.rect);
  const minX = Math.min(...zs.map((r) => r[0])) - 2;
  const minY = Math.min(...zs.map((r) => r[1])) - 2;
  const maxX = Math.max(...zs.map((r) => r[2])) + 2;
  const maxY = Math.max(...zs.map((r) => r[3])) + 2;
  const cam: [number, number, number] = topView ? [cx, 95, -cy + 0.01] : [cx + 52, 44, -cy + 58];
  return (
    <Canvas key={topView ? "top" : "3d"} shadows dpr={[1, 1.75]} camera={{ position: cam, fov: 42, near: 0.5, far: 600 }}
      onPointerMissed={() => onSelect(null)}>
      <color attach="background" args={["#dfe9f3"]} />
      <fog attach="fog" args={["#dfe9f3", 140, 320]} />
      <hemisphereLight args={["#ffffff", "#c9b99a", 0.7]} />
      <directionalLight position={[60, 90, 40]} intensity={1.6} castShadow shadow-mapSize={[2048, 2048]}
        shadow-camera-left={-80} shadow-camera-right={80} shadow-camera-top={80} shadow-camera-bottom={-80} />
      <Ground site={site} />
      <ZoneOverlays site={site} />
      <Fence minX={minX} minY={minY} maxX={maxX} maxY={maxY} />
      <Building site={site} points={points} />
      {site.crane && <Crane crane={site.crane} />}
      <Materials site={site} />
      <Truck at={P(maxX - 8, maxY - 4)} rot={Math.PI} />
      <Worker at={P(19, 25)} helmet={false} />
      <Worker at={P(21.5, 25.5)} helmet={false} />
      <Worker at={P(26, 22)} />
      <Worker at={P(33, 5)} />
      <Worker at={P(29, 8, 12)} />
      <Worker at={P(10, 7, 6)} />
      {devices.filter((d) => d.type === "drone").map((d) => <Drone key={d.id} d={d} />)}
      {devices.map((d) => <DeviceMarker key={d.id} d={d} />)}
      {points.filter((p) => filter.has(p.status)).map((p) => (
        <Pin key={p.n} p={p} selected={selected === p.n} onClick={() => onSelect(p.n)} />
      ))}
      <OrbitControls target={[cx, 4, -cy]} maxPolarAngle={topView ? 0.01 : Math.PI / 2.15} minDistance={20} maxDistance={190}
        enableRotate={!topView} enableDamping />
    </Canvas>
  );
}
