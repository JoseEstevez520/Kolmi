// Monospace is for what is code (a name with a dot or brackets, camelCase, a quoted string, a bare number); plain words stay in the text face.
const CODEY = /[._[\](){}=$"'`<>;]|^[a-z]+[A-Z]|^-?\d+(\.\d+)?$/

/** ' mono' when `value` looks like code, else ''. */
export const codey = (value) => (CODEY.test(String(value)) ? ' mono' : '')
