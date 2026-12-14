/** Small helpers for the "apply" affordance. The redirect itself is server-side (302). */

export const applyHref = (jobId: number): string => `/api/v1/jobs/${jobId}/apply`;

export async function copyText(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return false;
  }
}
