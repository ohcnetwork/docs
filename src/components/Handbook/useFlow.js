import {usePluginData} from '@docusaurus/useGlobalData';

/**
 * The title, description, URL and video of a current-release flow page,
 * published by plugins/handbook-flows.
 * @param {string} id the flow's path under flows/, e.g. clinical/patient/register-patient
 */
export default function useFlow(id) {
  const {flows} = /** @type {{flows: Record<string, any>}} */ (
    usePluginData('handbook-flows')
  );
  const flow = flows[id];
  if (!flow) {
    throw new Error(`No flow "${id}". Check the id against flows/ in the current release.`);
  }
  return flow;
}

export function anchorFor(id) {
  return `flow-${id.replace(/[^a-z0-9]+/gi, '-')}`;
}
