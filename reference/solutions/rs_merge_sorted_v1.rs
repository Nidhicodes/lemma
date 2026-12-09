let mut r: Vec<u64> = Vec::new();
let mut i: usize = 0;
let mut j: usize = 0;
while i < a.len() || j < b.len()
    invariant
        i <= a.len(), j <= b.len(), r.len() == i + j,
        a.len() + b.len() <= usize::MAX,
        forall|p: int, q: int| 0 <= p <= q < a.len() ==> a[p] <= a[q],
        forall|p: int, q: int| 0 <= p <= q < b.len() ==> b[p] <= b[q],
        forall|p: int, q: int| 0 <= p <= q < r.len() ==> r[p] <= r[q],
        forall|p: int| 0 <= p < r.len() && i < a.len() ==> r[p] <= a[i as int],
        forall|p: int| 0 <= p < r.len() && j < b.len() ==> r[p] <= b[j as int],
        forall|x: u64| r@.contains(x) <==>
            (a@.subrange(0, i as int).contains(x) || b@.subrange(0, j as int).contains(x)),
    decreases a.len() + b.len() - i - j,
{
    let ghost old_r = r@;
    let ghost pa = a@.subrange(0, i as int);
    let ghost pb = b@.subrange(0, j as int);
    proof {
        assert forall|y: u64| old_r.contains(y) <==> (pa.contains(y) || pb.contains(y)) by {};
    }
    let take_a = j >= b.len() || (i < a.len() && a[i] <= b[j]);
    let x = if take_a { a[i] } else { b[j] };
    r.push(x);
    proof {
        assert(r@ =~= old_r.push(x));
        assert forall|y: u64| r@.contains(y) <==> (old_r.contains(y) || y == x) by {
            if r@.contains(y) {
                let k = choose|k: int| 0 <= k < r@.len() && r@[k] == y;
                if k < old_r.len() { assert(old_r[k] == y); }
            }
            if old_r.contains(y) {
                let k = choose|k: int| 0 <= k < old_r.len() && old_r[k] == y;
                assert(r@[k] == y);
            }
            if y == x { assert(r@[old_r.len() as int] == x); }
        };
    }
    if take_a {
        proof {
            assert(a@.subrange(0, i as int + 1) =~= pa.push(x));
            assert forall|y: u64| pa.push(x).contains(y) <==> (pa.contains(y) || y == x) by {
                if pa.push(x).contains(y) {
                    let k = choose|k: int| 0 <= k < pa.push(x).len() && pa.push(x)[k] == y;
                    if k < pa.len() { assert(pa[k] == y); }
                }
                if pa.contains(y) {
                    let k = choose|k: int| 0 <= k < pa.len() && pa[k] == y;
                    assert(pa.push(x)[k] == y);
                }
                if y == x { assert(pa.push(x)[pa.len() as int] == x); }
            };
        }
        i = i + 1;
        proof {
            assert forall|y: u64| r@.contains(y) <==>
                (a@.subrange(0, i as int).contains(y) || b@.subrange(0, j as int).contains(y)) by {
                assert(old_r.contains(y) <==> (pa.contains(y) || pb.contains(y)));
            };
        }
    } else {
        proof {
            assert(b@.subrange(0, j as int + 1) =~= pb.push(x));
            assert forall|y: u64| pb.push(x).contains(y) <==> (pb.contains(y) || y == x) by {
                if pb.push(x).contains(y) {
                    let k = choose|k: int| 0 <= k < pb.push(x).len() && pb.push(x)[k] == y;
                    if k < pb.len() { assert(pb[k] == y); }
                }
                if pb.contains(y) {
                    let k = choose|k: int| 0 <= k < pb.len() && pb[k] == y;
                    assert(pb.push(x)[k] == y);
                }
                if y == x { assert(pb.push(x)[pb.len() as int] == x); }
            };
        }
        j = j + 1;
        proof {
            assert forall|y: u64| r@.contains(y) <==>
                (a@.subrange(0, i as int).contains(y) || b@.subrange(0, j as int).contains(y)) by {
                assert(old_r.contains(y) <==> (pa.contains(y) || pb.contains(y)));
            };
        }
    }
}
proof {
    assert(a@.subrange(0, a.len() as int) =~= a@);
    assert(b@.subrange(0, b.len() as int) =~= b@);
}
r
