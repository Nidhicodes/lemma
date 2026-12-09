if amt > from {
    None
} else if to > u64::MAX - amt {
    None
} else {
    Some((from - amt, to + amt))
}
