import json

from .crypto import uid


def routes(r, D, once):
    @r.post("/benchmarks/runs")
    def start(t=D):
        t.allow("RESEARCHER")

        def execute():
            from benchmark.runner import run

            data = run()
            report = dict(id=uid(), status="COMPLETE", **data)
            t.put("benchmark", report["id"], report)
            t.event("BENCHMARK", report["id"], dataset=data["dataset"])
            return report

        return once(t, execute)

    @r.get("/benchmarks/runs/{id}")
    def report(id: str, t=D):
        t.allow("RESEARCHER")
        if id == "latest":
            row = t.sql(
                "select body from objects where kind='benchmark' order by rowid desc limit 1"
            ).fetchone()
            return json.loads(row[0]) if row else None
        return t.get("benchmark", id)

    @r.get("/overview")
    def overview(hours: int = 24, t=D):
        t.allow("OPERATOR", "VIEWER")
        counts = {
            r[0]: r[1]
            for r in t.sql("select state,count(*) from versions group by state")
        }
        events = [
            json.loads(row[0])
            for row in t.sql(
                "select body from audit where json_extract(body,'$.at')>=? order by seq desc limit 500",
                (t.now - 3600 * min(max(hours, 1), 720),),
            )
        ]
        return dict(
            counts=counts,
            events=events,
            edges=t.sql("select count(*) from edges").fetchone()[0],
            sources=t.sql("select count(*) from sources").fetchone()[0],
            risk=t.sql(
                "select count(*) from versions where state='ACTIVE' and json_array_length(body,'$.risk')>0"
            ).fetchone()[0],
        )
