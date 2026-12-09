let mut r: Vec<u64> = Vec::new();
let mut k: usize = 0;
while k < v.len()
    invariant
        k <= v.len(),
        forall|i: int, j: int| 0 <= i <= j < v.len() ==> v[i] <= v[j],
        forall|i: int, j: int| 0 <= i < j < r.len() ==> r[i] < r[j],
        forall|x: u64| r@.contains(x) <==> v@.subrange(0, k as int).contains(x),
        r.len() > 0 ==> k > 0 && r[r.len() - 1] == v[k - 1],
        r.len() == 0 ==> k == 0,
    decreases v.len() - k,
{
    let x = v[k];
    let ghost old_r = r@;
    let ghost pre = v@.subrange(0, k as int);
    proof {
        assert forall|y: u64| old_r.contains(y) <==> pre.contains(y) by {};
        assert(v@.subrange(0, k as int + 1) =~= pre.push(x));
        assert forall|y: u64| pre.push(x).contains(y) <==> (pre.contains(y) || y == x) by {
            if pre.push(x).contains(y) {
                let i = choose|i: int| 0 <= i < pre.push(x).len() && pre.push(x)[i] == y;
                if i < pre.len() { assert(pre[i] == y); }
            }
            if pre.contains(y) {
                let i = choose|i: int| 0 <= i < pre.len() && pre[i] == y;
                assert(pre.push(x)[i] == y);
            }
            if y == x { assert(pre.push(x)[pre.len() as int] == x); }
        };
    }
    if r.len() == 0 || r[r.len() - 1] != x {
        r.push(x);
        proof {
            assert(r@ =~= old_r.push(x));
            assert forall|y: u64| r@.contains(y) <==> (old_r.contains(y) || y == x) by {
                if r@.contains(y) {
                    let i = choose|i: int| 0 <= i < r@.len() && r@[i] == y;
                    if i < old_r.len() { assert(old_r[i] == y); }
                }
                if old_r.contains(y) {
                    let i = choose|i: int| 0 <= i < old_r.len() && old_r[i] == y;
                    assert(r@[i] == y);
                }
                if y == x { assert(r@[old_r.len() as int] == x); }
            };
        }
    } else {
        proof {
            assert(old_r[old_r.len() - 1] == x);
            assert(old_r.contains(x));
            assert forall|y: u64| r@.contains(y) <==> (old_r.contains(y) || y == x) by {};
        }
    }
    proof {
        assert forall|y: u64| r@.contains(y) <==> v@.subrange(0, k as int + 1).contains(y) by {
            assert(old_r.contains(y) <==> pre.contains(y));
        };
    }
    k = k + 1;
}
proof {
    assert(v@.subrange(0, v.len() as int) =~= v@);
}
r
