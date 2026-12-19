import cytoscape from "cytoscape";
import { useEffect, useRef } from "react";
import { short, type Obj } from "./service";
export function Network({
  data,
  pick,
  selected,
}: {
  data: Obj;
  pick: (x: Obj) => void;
  selected?: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!data?.nodes?.length) return;
    const cy = cytoscape({
      container: ref.current,
      elements: [
        ...data.nodes.map((v: Obj) => ({
          data: {
            id: v.version,
            title: (v.source_id ? "Source " : "Derived ") + short(v.version),
            color:
              v.state !== "ACTIVE"
                ? "#ff7687"
                : v.risk.length
                  ? "#efb863"
                  : "#51daca",
            shape: v.source_id ? "round-rectangle" : "diamond",
          },
        })),
        ...data.edges.map((e: Obj) => ({
          data: { ...e, label: e.kind.replaceAll("_", " ").toLowerCase() },
        })),
      ],
      layout: {
        name: "breadthfirst",
        directed: true,
        padding: 42,
        spacingFactor: 1.3,
      },
      maxZoom: 1.35,
      minZoom: 0.1,
      style: [
        {
          selector: "node",
          style: {
            "background-color": "#162834",
            "border-width": 2,
            "border-color": "data(color)",
            shape: "data(shape)" as any,
            label: "data(title)",
            color: "#cad9e2",
            "font-size": 10,
            "text-margin-y": 8,
            "text-valign": "bottom",
            width: 36,
            height: 32,
          },
        },
        {
          selector: "edge",
          style: {
            "curve-style": "bezier",
            "target-arrow-shape": "triangle",
            "line-color": "#738eb0",
            "target-arrow-color": "#738eb0",
            width: 1.5,
            label: "data(label)",
            "font-size": 8,
            "text-background-color": "#101923",
            "text-background-opacity": 1,
            color: "#c2b2f4",
          },
        },
        {
          selector: 'edge[kind="POTENTIAL_CONTEXT"]',
          style: { "line-style": "dashed" },
        },
        {
          selector: "node:selected",
          style: { "background-color": "#366c76", "border-width": 4 },
        },
        {
          selector: ".trace",
          style: {
            "line-color": "#50e0cc",
            "target-arrow-color": "#50e0cc",
            width: 3,
          },
        },
      ],
    });
    cy.on("tap", "node", (e) =>
      pick(data.nodes.find((n: Obj) => n.version === e.target.id)),
    );
    if (selected) {
      const n = cy.getElementById(selected);
      n.select();
      n.predecessors().edges().addClass("trace");
      n.successors().edges().addClass("trace");
    }
    const ro = new ResizeObserver(() => {
      cy.resize();
      cy.fit(undefined, 45);
    });
    ro.observe(ref.current!);
    return () => {
      ro.disconnect();
      cy.destroy();
    };
  }, [data, selected]);
  return (
    <div
      ref={ref}
      className="network"
      aria-label="Dependency graph. Select versions with the list below."
    />
  );
}
