import { useEffect, useRef } from "react";

/**
 * Signature element: an ECG-style pulse line.
 * Idle state: a gentle, mostly-flat wandering line.
 * On diagnosis: draws a sharp spike and settles, echoing the confidence score.
 */
export default function PulseHeader({ confidence }) {
  const pathRef = useRef(null);
  const width = 600;
  const height = 54;
  const mid = height / 2;

  const idlePath = buildIdlePath(width, mid);
  const spikePath = confidence != null ? buildSpikePath(width, mid, confidence) : idlePath;

  useEffect(() => {
    const el = pathRef.current;
    if (!el) return;
    const length = el.getTotalLength();
    el.style.strokeDasharray = `${length}`;
    el.style.strokeDashoffset = `${length}`;
    el.getBoundingClientRect(); // force reflow
    el.style.transition = "stroke-dashoffset 1.1s ease-out";
    el.style.strokeDashoffset = "0";
  }, [confidence]);

  return (
    <div className="pulse-wrap">
      <svg viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="none">
        <path
          ref={pathRef}
          className={`pulse-line ${confidence == null ? "idle" : ""}`}
          d={confidence != null ? spikePath : idlePath}
        />
      </svg>
    </div>
  );
}

function buildIdlePath(w, mid) {
  // gentle flat line with small periodic blips
  let d = `M0 ${mid}`;
  const segment = 60;
  for (let x = segment; x < w; x += segment) {
    if ((x / segment) % 3 === 0) {
      d += ` L${x - 10} ${mid} L${x - 4} ${mid - 8} L${x + 2} ${mid + 8} L${x + 8} ${mid} L${x + segment - 10} ${mid}`;
    } else {
      d += ` L${x} ${mid}`;
    }
  }
  d += ` L${w} ${mid}`;
  return d;
}

function buildSpikePath(w, mid, confidence) {
  // flat, then one confident spike scaled by confidence, then settle flat
  const spikeX = w * 0.42;
  const amp = 6 + confidence * (mid - 10);
  let d = `M0 ${mid}`;
  d += ` L${spikeX - 24} ${mid}`;
  d += ` L${spikeX - 12} ${mid + amp * 0.35}`;
  d += ` L${spikeX} ${mid - amp}`;
  d += ` L${spikeX + 10} ${mid + amp * 0.5}`;
  d += ` L${spikeX + 22} ${mid}`;
  d += ` L${w} ${mid}`;
  return d;
}
