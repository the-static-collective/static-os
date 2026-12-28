export const DISTINCTION_SCHEMA = 'memento.distinction-runtime/v0';

const clone = value => JSON.parse(JSON.stringify(value));
const assert = (condition, message) => { if (!condition) throw new Error(message); };
const pad = n => String(n).padStart(4, '0');
const clean = (value, max = 220) => typeof value === 'string' && value.trim().length > 0 && value.trim().length <= max;

const DEFAULT_CONSTITUTIONS = {
  identity: { minimumSupport: 1, requiredGates: ['self-disposition'] },
  affordance: { minimumSupport: 1, requiredGates: ['local-admission'] },
  relation: { minimumSupport: 1, requiredGates: ['mutual-recognition'] },
  'place-meaning': { minimumSupport: 1, requiredGates: ['local-admission'] },
  practice: { minimumSupport: 1, requiredGates: ['local-admission'] },
  generic: { minimumSupport: 1, requiredGates: ['local-admission'] },
};

function event(state, kind, data = {}) {
  const record = { id: 'dist:event-' + pad(state.events.length + 1), kind, authority: 'none', ...data };
  state.events.push(record);
  return record;
}
function distinction(state, id) {
  const found = state.distinctions.find(item => item.id === id);
  assert(found, 'Unknown distinction');
  return found;
}
function power(state, id) {
  const found = state.powers.find(item => item.id === id);
  assert(found, 'Unknown power');
  return found;
}
function gateSatisfied(record, required) {
  return record.gates.some(gate => gate.kind === required && gate.disposition === 'accept');
}
function canAdmit(record) {
  return record.supportEventIds.length >= record.constitution.minimumSupport &&
    record.constitution.requiredGates.every(required => gateSatisfied(record, required));
}

export function createDistinctionRuntime({ worldId = 'local-world' } = {}) {
  return {
    schema: DISTINCTION_SCHEMA,
    authority: 'none',
    worldId,
    distinctions: [],
    powers: [],
    transmissions: [],
    events: [],
    laws: [
      'INFERENCE != ADMISSION',
      'NAME != HISTORY',
      'STATUS != POWER',
      'COUNTEREVIDENCE SUSPENDS POWER != ERASES EVENT',
      'TRANSMISSION != UNIVERSALITY',
    ],
    nonclaims: [
      'not MEMENTO canon',
      'not a universal ontology',
      'not authority to decide a person identity without their disposition',
    ],
  };
}

export function proposeDistinction(state, {
  kind = 'generic', label, claim, subjectRefs = [], contextRef = 'local',
  proposerRef = 'world', basisRefs = [], sourceRef = null,
  constitution = null, supersedesId = null,
} = {}) {
  assert(state?.schema === DISTINCTION_SCHEMA, 'Invalid runtime');
  assert(clean(kind, 80) && clean(label, 120) && clean(claim), 'Bad distinction');
  assert(Array.isArray(basisRefs) && basisRefs.length > 0, 'Distinction needs basis');
  const s = clone(state);
  if (supersedesId) distinction(s, supersedesId);
  const policy = constitution || DEFAULT_CONSTITUTIONS[kind] || DEFAULT_CONSTITUTIONS.generic;
  assert(Number.isInteger(policy.minimumSupport) && policy.minimumSupport >= 1, 'Bad minimum support');
  assert(Array.isArray(policy.requiredGates), 'Bad required gates');
  const id = 'distinction-' + pad(s.distinctions.length + 1);
  const proposed = event(s, 'distinction-proposed', {
    distinctionId: id, distinctionKind: kind, basisRefs: clone(basisRefs), proposerRef,
    outcome: 'candidate-only', nonclaim: 'Proposal does not establish status or power',
  });
  s.distinctions.push({
    id, kind, label, claim, subjectRefs: clone(subjectRefs), contextRef, proposerRef, sourceRef,
    basisRefs: clone(basisRefs), proposalEventId: proposed.id, supportEventIds: [],
    contestEventIds: [], gates: [], constitution: clone(policy), status: 'proposed',
    admittedEventId: null, suspendedEventId: null, supersedesId, supersededById: null,
    powerIds: [], authority: 'none',
  });
  return s;
}

export function supportDistinction(state, id, { basisRefs = [], supporterRef = 'witness' } = {}) {
  assert(state?.schema === DISTINCTION_SCHEMA, 'Invalid runtime');
  assert(Array.isArray(basisRefs) && basisRefs.length > 0, 'Support needs basis');
  const s = clone(state), d = distinction(s, id);
  assert(!['refused', 'superseded'].includes(d.status), 'Closed distinction cannot be supported');
  const e = event(s, 'distinction-supported', {
    distinctionId: id, supporterRef, basisRefs: clone(basisRefs),
    outcome: 'support-added', nonclaim: 'Support does not establish universality',
  });
  d.supportEventIds.push(e.id);
  d.basisRefs = [...new Set([...d.basisRefs, ...basisRefs])];
  if (d.status === 'proposed' || d.status === 'held') d.status = 'supported';
  return s;
}

export function recordGate(state, id, {
  kind, actorRef, disposition = 'accept', basisRefs = [],
} = {}) {
  assert(state?.schema === DISTINCTION_SCHEMA, 'Invalid runtime');
  assert(clean(kind, 100) && clean(actorRef, 140), 'Gate needs kind and actor');
  assert(['accept', 'refuse', 'hold'].includes(disposition), 'Bad gate disposition');
  const s = clone(state), d = distinction(s, id);
  const e = event(s, 'constitution-gate', {
    distinctionId: id, gateKind: kind, actorRef, disposition, basisRefs: clone(basisRefs),
    outcome: kind + ':' + disposition,
  });
  d.gates.push({ kind, actorRef, disposition, basisRefs: clone(basisRefs), eventId: e.id });
  if (kind === 'self-disposition' && disposition === 'refuse') d.status = 'refused';
  if (kind === 'self-disposition' && disposition === 'hold') d.status = 'held';
  return s;
}

export function admitDistinction(state, id, { admittedBy = 'local-constitution' } = {}) {
  assert(state?.schema === DISTINCTION_SCHEMA, 'Invalid runtime');
  const s = clone(state), d = distinction(s, id);
  assert(!['refused', 'superseded'].includes(d.status), 'Closed distinction cannot be admitted');
  assert(canAdmit(d), 'Constitution not satisfied');
  d.status = 'admitted';
  d.admittedEventId = event(s, 'distinction-admitted', {
    distinctionId: id, admittedBy, outcome: 'status-active',
    nonclaim: 'Admitted status does not imply unspecified powers',
  }).id;
  return s;
}

export function grantPower(state, id, {
  kind, label, action, contextRef = null, basisRefs = [], transmissible = false,
} = {}) {
  assert(state?.schema === DISTINCTION_SCHEMA, 'Invalid runtime');
  assert(clean(kind, 100) && clean(label, 140) && clean(action), 'Bad power');
  const s = clone(state), d = distinction(s, id);
  assert(d.status === 'admitted', 'Only admitted distinctions can receive powers');
  const powerId = 'power-' + pad(s.powers.length + 1);
  const e = event(s, 'power-granted', {
    powerId, distinctionId: id, powerKind: kind, basisRefs: clone(basisRefs),
    outcome: 'executable-consequence', nonclaim: 'Power is scoped to its declared context',
  });
  s.powers.push({
    id: powerId, distinctionId: id, kind, label, action, contextRef: contextRef || d.contextRef,
    basisRefs: clone(basisRefs), grantedEventId: e.id, status: 'active',
    transmissible: Boolean(transmissible), authority: 'none',
  });
  d.powerIds.push(powerId);
  return s;
}

export function contestDistinction(state, id, {
  basisRefs = [], challengerRef = 'witness', reason = 'counterevidence',
} = {}) {
  assert(state?.schema === DISTINCTION_SCHEMA, 'Invalid runtime');
  assert(Array.isArray(basisRefs) && basisRefs.length > 0, 'Contest needs basis');
  const s = clone(state), d = distinction(s, id);
  const e = event(s, 'distinction-contested', {
    distinctionId: id, challengerRef, basisRefs: clone(basisRefs), reason,
    outcome: 'suspended-pending-revision',
    nonclaim: 'Contest does not erase supporting history',
  });
  d.contestEventIds.push(e.id);
  d.status = 'suspended';
  d.suspendedEventId = e.id;
  d.powerIds.forEach(powerId => { power(s, powerId).status = 'suspended'; });
  return s;
}

export function renameIdentity(state, id, {
  subjectRef, newLabel, newClaim = null, basisRefs = [],
} = {}) {
  assert(state?.schema === DISTINCTION_SCHEMA, 'Invalid runtime');
  assert(clean(subjectRef, 140) && clean(newLabel, 120), 'Rename needs subject and label');
  let s = clone(state), old = distinction(s, id);
  assert(old.kind === 'identity', 'Only identity distinctions can be renamed');
  assert(old.subjectRefs.includes(subjectRef), 'Subject mismatch');
  const renameEvent = event(s, 'identity-renamed', {
    distinctionId: id, subjectRef, newLabel, basisRefs: clone(basisRefs),
    outcome: 'new-address-requested',
    nonclaim: 'Renaming does not rewrite prior identity events',
  });
  old.status = 'superseded';
  old.powerIds.forEach(powerId => { power(s, powerId).status = 'superseded'; });
  s = proposeDistinction(s, {
    kind: 'identity', label: newLabel,
    claim: newClaim || subjectRef + ' may be addressed as ' + newLabel,
    subjectRefs: clone(old.subjectRefs), contextRef: old.contextRef, proposerRef: subjectRef,
    basisRefs: [...new Set([...old.basisRefs, old.proposalEventId, renameEvent.id, ...basisRefs])],
    sourceRef: old.id, constitution: old.constitution, supersedesId: old.id,
  });
  const next = s.distinctions.at(-1);
  s = supportDistinction(s, next.id, { basisRefs: [renameEvent.id], supporterRef: subjectRef });
  s = recordGate(s, next.id, {
    kind: 'self-disposition', actorRef: subjectRef, disposition: 'accept', basisRefs: [renameEvent.id],
  });
  s = admitDistinction(s, next.id, { admittedBy: subjectRef });
  distinction(s, old.id).supersededById = next.id;
  return s;
}

export function transmitPower(state, powerId, {
  fromRef, toRef, mode = 'demonstration', basisRefs = [],
} = {}) {
  assert(state?.schema === DISTINCTION_SCHEMA, 'Invalid runtime');
  assert(clean(fromRef, 140) && clean(toRef, 140) && clean(mode, 100), 'Bad transmission');
  assert(Array.isArray(basisRefs) && basisRefs.length > 0, 'Transmission needs basis');
  const s = clone(state), p = power(s, powerId);
  assert(p.status === 'active', 'Only active powers can be transmitted');
  assert(p.transmissible, 'Power is not transmissible');
  const id = 'transmission-' + pad(s.transmissions.length + 1);
  const e = event(s, 'power-transmitted', {
    transmissionId: id, powerId, fromRef, toRef, mode, basisRefs: clone(basisRefs),
    outcome: 'inherited-possibility',
    nonclaim: 'Transmission does not prove reproduction or universality',
  });
  s.transmissions.push({
    id, powerId, distinctionId: p.distinctionId, fromRef, toRef, mode,
    basisRefs: clone(basisRefs), eventId: e.id, status: 'available-to-recipient', authority: 'none',
  });
  return s;
}

export function importRelationalAffordance(state, field, affordanceId, {
  claim = null, contextRef = null, proposerRef = 'rfa-adapter',
} = {}) {
  assert(state?.schema === DISTINCTION_SCHEMA, 'Invalid runtime');
  assert(field?.schema === 'memento.indwelling-relational-fractal-affordance/v0', 'Expected relational affordance field');
  const source = field.affordanceSchemas.find(item => item.id === affordanceId);
  assert(source, 'Unknown relational affordance');
  const sourceActs = source.sourceActIds || [];
  assert(sourceActs.length > 0, 'Relational affordance needs source acts');
  let s = proposeDistinction(state, {
    kind: 'affordance', label: source.label || affordanceId,
    claim: claim || (source.label || affordanceId) + ' is a locally evidenced action possibility',
    subjectRefs: clone(source.signature?.participantKinds || []),
    contextRef: contextRef || field.worldId || 'local', proposerRef,
    basisRefs: sourceActs.map(id => 'rfa:' + id), sourceRef: 'rfa:' + affordanceId,
  });
  const id = s.distinctions.at(-1).id;
  s = supportDistinction(s, id, {
    basisRefs: sourceActs.map(actId => 'rfa:' + actId), supporterRef: 'rfa-witnessed-acts',
  });
  if (source.admittedEventId) {
    const admitted = field.events?.find(item => item.id === source.admittedEventId);
    s = recordGate(s, id, {
      kind: 'local-admission', actorRef: admitted?.participantRef || 'rfa-local-participant',
      disposition: 'accept', basisRefs: ['rfa:' + source.admittedEventId],
    });
  }
  return s;
}

export function availablePowers(state, { distinctionId = null } = {}) {
  assert(state?.schema === DISTINCTION_SCHEMA, 'Invalid runtime');
  return clone(state.powers.filter(item =>
    item.status === 'active' && (!distinctionId || item.distinctionId === distinctionId)));
}
