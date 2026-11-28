export function getErrorMessage(error, fallback = 'Something went wrong.') {
  const data = error?.response?.data;
  if (!data) return fallback;
  if (typeof data.detail === 'string') return data.detail;
  if (Array.isArray(data.non_field_errors)) return data.non_field_errors.join(' ');
  if (typeof data === 'object') {
    const firstVal = Object.values(data)[0];
    if (Array.isArray(firstVal)) return firstVal.join(' ');
    if (typeof firstVal === 'string') return firstVal;
  }
  return fallback;
}