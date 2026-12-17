"""Evaluate the extracted guards on a deterministic representative of each table row."""
import hashlib
import csv
import io
import sys
import z3 as z
import semantics as m

sys.path.insert(0, str(m.HERE / "permissions"))
import permissions  # noqa: E402


def main():
    if not __debug__:
        sys.exit("assertions disabled")
    permissions.inputs()
    m.verify()
    names = (
        "gift assignment policy accept due review ready dispute increase decrease "
        "decrease cancel settle settle timeoutSettle forfeit"
    ).split()
    out = io.StringIO()
    wr = csv.writer(out, lineterminator="\n")
    labels = ("action stage actor E R paused time N source_result "
              "phase_after E_after events")
    wr.writerow(labels.split())
    mask = permissions.read_grid()
    reached = set()
    success = 0
    for p, u, e, r, paused in permissions.starts():
        phase = [0, 1, 1, 2, 2, 3, 3, 4, 6, 5][p]
        # Always build expiry from the most recent anchor. Non-zero actors
        # 1/2/3 are buyer, current contractor and outsider respectively.
        now = [1, 12, 13, 15, 16, 18, 19, 19, 19, 19][p]
        fixed = {
            m.P: phase,
            m.start: 3 if phase else 0,
            m.ready: 6 if phase >= 2 else 0,
            m.raised: 9 if phase >= 3 else 0,
            m.du: 10,
            m.rev: 10,
            m.dis: 10,
            m.B: 1,
            m.S: 2,
            m.who: u + 1,
            m.now: now,
            m.E: e,
            m.old: e,
            m.selected: 3,
            m.choice: 2,
            m.T: 0,
            m.recipient: 4,
            m.bps: 500,
            m.policy: 1,
            m.delta: 1,
            m.newDue: 11,
            m.newReview: 11,
        }
        for a, name in enumerate(names):
            n = 0 if a == permissions.ZERO else 1
            fixed[m.N] = n
            fixed[m.value] = int(name in ("gift", "increase"))
            vals = [(k, z.IntVal(v)) for k, v in fixed.items()]
            vals.extend([(m.paused, z.BoolVal(paused)), (m.granted, z.BoolVal(r))])

            def evaluate(v):
                if isinstance(v, (bool, int)):
                    return v
                result = z.simplify(z.substitute(v, *vals))
                if z.is_int_value(result):
                    return result.as_long()
                assert z.is_true(result) or z.is_false(result), result
                return z.is_true(result)

            mach = m.actions[name]
            # Two business actions share the exact settle selector. The caller
            # distinguishes these, so compare the selector once and project it.
            ok = evaluate(mach.ok)
            if name == "settle":
                assert ok == any(
                    permissions.permit(p, u, e, r, paused, x) for x in (12, 13)
                )
                ok = ok and u == (0 if a == 12 else 1)
            guard = permissions.permit(p, u, e, r, paused, a)
            assert ok == guard, (a, p, u, e, r, paused, ok, guard)
            if not ok:
                continue
            success += 1
            next_p, next_e, _, _, _ = permissions.step(p, e, r, a)
            end = evaluate(mach.state["state"])
            amount = evaluate(mach.state["escrow"])
            assert end == [0, 1, 1, 2, 2, 3, 3, 4, 6, 5][next_p] and amount == next_e
            events = [key for key, path, args in mach.events if evaluate(path)]
            wr.writerow(
                [
                    permissions.ACT[a],
                    permissions.PH[p],
                    permissions.WHO[u],
                    e,
                    int(r),
                    int(paused),
                    now,
                    n,
                    "allowed",
                    end,
                    amount,
                    " ".join(events),
                ]
            )
            reached.add((a, p, u))
    expected = {
        (a, p, u)
        for a, line in enumerate(mask)
        for p, tag in enumerate(line)
        for u in {"·": [], "买": [0], "卖": [1], "双": [0, 1], "全": [0, 1, 2]}[tag]
    }
    assert success == 266 and reached == expected and len(reached) == 40
    print(
        "2880 guard comparisons, 266 allowed, 40 distinct action/stage/actor witnesses"
    )
    assert not sys.argv[1:] and hashlib.sha256(out.getvalue().encode()).hexdigest() == "f3a85c002c56e8ca421f56cb64a17c5b93dd72a0bb4d978f65b5bce8141b8526"


if __name__ == "__main__":
    main()
