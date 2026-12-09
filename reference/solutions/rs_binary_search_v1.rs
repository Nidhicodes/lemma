let mut lo: usize = 0;
let mut hi: usize = v.len();
while lo < hi
    invariant
        lo <= hi <= v.len(),
        forall|i: int| 0 <= i < v.len() ==> v[i] == key ==> lo <= i < hi,
        forall|i: int, j: int| 0 <= i <= j < v.len() ==> v[i] <= v[j],
    decreases hi - lo,
{
    let mid = lo + (hi - lo) / 2;
    if v[mid] == key {
        return Some(mid);
    } else if v[mid] < key {
        lo = mid + 1;
    } else {
        hi = mid;
    }
}
None
