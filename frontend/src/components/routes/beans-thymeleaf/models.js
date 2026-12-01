// A Model is written in the data as a list of [name, value] pairs: the order of its rows is part of
// what is shown, and a stored JSON object does not keep its keys in order.
export const toModel = (m) => (Array.isArray(m) ? Object.fromEntries(m) : m)
