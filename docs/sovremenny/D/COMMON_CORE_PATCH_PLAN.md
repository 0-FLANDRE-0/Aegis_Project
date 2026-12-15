# SOV_D common missile-core patch plan

Status: **IMPLEMENTED / FINAL EVIDENCE RECORDED SEPARATELY**

This note is the preserved implementation map used by the deterministic
builder; executable changes live in `build.py`, `sov_d_common_core.js`, and
`sov_d_runtime.js`.  Every new branch is selected by a
9M38 entity-owned provider/profile; when that provider is absent the existing
DDG/CG path must return the same numerical result and consume the same RNG
draws as SOV_C.

## 1. Non-negotiable ownership boundary

The common core may own:

- missile dynamics, onboard navigation, weapon-link packet transport;
- physical SARH echo synthesis, anonymous measurement cells, seeker EKF;
- PN, fuze, fragments/damage, and read-only presentation DTOs.

SOV_D owns:

- two non-VLS launchers, their 24-round magazines and 12 s feed cycles;
- the six 3R90 Orekh/OP-3 assignments (legacy runtime prefix `MR90`), masks,
  servo/emission state and damage/EMCON;
- the observed ship track supplied to the radio-correction link.

No guidance accessor may receive a truth entity, truth ID, or truth position.
Truth remains legal only in RF synthesis, dynamics, collision, fuze, damage,
and explicitly labelled diagnostics.

## 2. Profile identities and registry additions

Use these identities consistently:

```js
const SOV_D_M22_PROFILE_ID = '9M38_URAGAN_EARLY_SIM';
const SOV_D_M22_NAV_ID = 'M22_9M38_INS_D';
const SOV_D_M22_LOFT_ID = 'M22_9M38_RAIL_DIRECT_D';
const SOV_D_M22_SIXDOF_ID = 'M22_9M38_6DOF_LITE_D';
const SOV_D_M22_WARHEAD_ID = 'M22_9M38';
const SOV_D_M22_FUZE_ID = '9M38_TDD_SIM_D';
```

Add `M22_9M38_INS_D` to `SAM_NAV_B1_PROFILES` (the spread into
`MISSILE_NAV_B2_PROFILES` then includes it automatically):

```js
M22_9M38_INS_D:Object.freeze({
  id:'M22_9M38_INS_D', source:'SIM_TUNED', mode:'INS',
  initialPosErrorM:9, initialVelErrorMps:.14,
  accelBiasMps2:.0052, biasWalkMps3:.000022,
  accelNoiseMps2:.0021, gpsAid:false
})
```

These are game error-model values, not 9M38 public specifications.  Do not
derive them from SM-2 values or tune them after observing hit rate.

Add the binding without changing existing entries:

```diff
 const WEAPON_LINK_B3_BINDINGS=Object.freeze({
   ...,
+  M22_9M38_INS_D:'STANDARD_INS_LINK_B3',
   ...
 });
```

The missile profile must be a new top-level member of
`SAM_MISSILE_PROFILES`.  Required discriminators are:

```js
9M38_URAGAN_EARLY_SIM:{
  id:'9M38_URAGAN_EARLY_SIM', displayName:'9M38 (M-22 Uragan)',
  sourceBasis:'PUBLIC_TECHNICAL_EARLY_9M38+ANALOG_9M38M1+SIM_TUNED',
  role:'NAVAL_AREA_AIR_DEFENSE_MEDIUM_RANGE',
  seekerType:'SARH',
  guidanceConcept:'PSEUDO_INERTIAL_RADIO_CORRECTION_PLUS_SARH_PN',
  guidanceLaw:'PN_ONLY', terminalAuthority:'SARH_CAPTURE',
  navProfileId:'M22_9M38_INS_D', launchType:'MS196_SINGLE_RAIL',
  requiresIlluminator:true,
  loftProfileId:'M22_9M38_RAIL_DIRECT_D',
  sixDofProfileId:'M22_9M38_6DOF_LITE_D',
  lengthM:5.50, diameterM:.400, massKg:685,
  refAreaM2:Math.PI*.2*.2,
  publicControlSpanM:.860, publicWingSpanM:.702,
  publicWarheadMassKg:70,
  publicEngagementRangeKm:Object.freeze({min:3.5,normalMax:25,conditionalMax:30}),
  publicEngagementAltitudeM:Object.freeze({min:25,maxLow:18000,maxHigh:20000}),
  publicFlightSpeedMps:Object.freeze({publishedLow:850,publishedHigh:1000}),
  effectiveRangeKmGameplay:25, maxFlightTimeS:65,
  terminalRangeKm:12, endgameRangeKm:2.4,
  basePN:3.5, terminalPN:4.0,
  apnGain:0, zemGain:0, zemMaxG:0,
  maxGSeaLevel:19, maxGHighAlt:12,
  finAuthority:1, tvcEnabled:false,
  // Detection/fuze numbers remain SIM_TUNED and must be bound to 9M38_TDD_SIM_D.
  fuzeProfileId:'9M38_TDD_SIM_D', warheadProfileId:'M22_9M38',
  propulsionProfileId:'9M38_EARLY_DUAL_MODE_D',
  aero:{/* dedicated SIM_TUNED 400 mm body values; no SM-2 numeric clone */},
  propulsion:{/* 15 s total, dual-mode, early 9M38; phase split/thrust SIM_TUNED */}
}
```

`685 kg / 70 kg` and the early performance row are direct early-9M38 values.
`5.50 m / 0.400 m / 0.702 m / 0.860 m`, the single-chamber description, and
any dry/propellant ledger derived from the M1 manual are `ANALOG_9M38M1`.
The visual GLB may use 5.55 m to match
its documented family envelope; collision/dynamics stay on the selected early
profile and report the distinction.

Add a dedicated direct/rail trajectory entry to
`SAM_LOFT_PROFILE_REGISTRY`.  It must not be added to
`SAM_LOFT_B4_PROFILES` and must not opt into Kappa:

```js
M22_9M38_RAIL_DIRECT_D:Object.freeze({
  id:'M22_9M38_RAIL_DIRECT_D', mode:'rail_direct', enabled:true,
  nominalRmaxKm:25, minRmaxKm:3.5, maxRmaxKm:30,
  launch:Object.freeze({initialPitchDeg:0, launchClearAltM:0,
    turnStartUrgentM:0,turnStartNormalM:0,turnStartLongM:0,
    attitudeUrgentM:0,attitudeNormalM:0,attitudeLongM:0,
    exitUrgentM:0,exitNormalM:0,exitLongM:0,
    directPitchFloorDeg:-12,trackPitchFloorDeg:-12,maxLaunchLoftPitchDeg:0,
    pitchCeilingDeg:75,minForwardUrgentMps:0,minForwardNormalMps:0,
    minForwardLongMps:0,maxVelPitchUrgentDeg:80,maxVelPitchNormalDeg:80,
    maxVelPitchLongDeg:80,headingToleranceDeg:180,pitchToleranceDeg:180,
    pitMinS:0,pitMaxS:0,lookaheadM:500,seaMarginM:8,seaLookaheadS:.55,
    hardRateCapDegS:120,commitRateCapDegS:100,hardGain:3,commitGain:2.5}),
  loft:Object.freeze({minRangeFrac:2,fullRangeFrac:2,tgoMinS:999,
    tgoFullS:999,qMinPa:0,qOptLowPa:1,qOptHighPa:2,qTooHighPa:3,
    qLowFloor:1,qHighFloor:1,cruiseAltMinM:0,cruiseAltMaxM:0,
    maxPitchDeg:0,terminalBlendStartKm:12,terminalBlendFullKm:5,
    urgencySuppression:1,targetHighGain:0,targetLowGain:0}),
  provenance:'PUBLIC_RANGE_ENVELOPE+SIM_TUNED_RAIL_CONTROL'
})
```

The exact launch-profile fields must be verified against
`_samBuildAdaptiveTrajectoryPlan()` before ACTIVE.  If the generic planner
cannot represent a rail release without generating a VLS pitch-over, add a
profile-mode branch there; do not fake `vlsPhase=true`.

Add a dedicated `SAM_6DOF_LITE_REGISTRY` entry.  Geometry/mass/G anchors may
use 5.50 m, 0.400 m, 685 kg and 19 g; aerodynamic derivatives, inertia
distribution, actuator rates and AoA limits are `SIM_TUNED`.  Do not spread or
modify any frozen Standard Missile profile/hash group.

## 3. Weapon-link provider seam

The existing transport hardcodes the active ship and global track map.  Add
an optional entity provider without changing the fallback evaluation order:

```js
function weaponLinkB3ProviderD(m){return m?._weaponLinkProviderD??null;}
function weaponLinkB3ProviderValueD(provider,key,...args){
  const v=provider?.[key];return typeof v==='function'?v(...args):v;
}
```

In `weaponLinkB3Init`:

```js
const provider=weaponLinkB3ProviderD(m),
  providerLauncher=weaponLinkB3ProviderValueD(provider,'launcherId',m),
  launcherId=providerLauncher==null?(ACTIVE_SHIP_RUNTIME.entityId??'ACTIVE'):providerLauncher;
m._weaponLinkB3=WEAPON_LINK_B3.create(p,{id:m.id,seed:SIM_SEED_BASE,
  launcherId,trackId:m.assignedTargetId??null,
  launchStep:simStepCounter,durationS:duration});
```

In `weaponLinkB3Tick`, preserve the old expressions verbatim in the no-provider
branch.  Provider methods are:

```text
track(trackId, missile, nowStep) -> observed track-like object or null
uplinkAvailable(missile, nowStep, linkRuntime) -> boolean
downlinkAvailable(missile, nowStep, linkRuntime) -> boolean
```

Suggested shape:

```js
const provider=weaponLinkB3ProviderD(m);
const uplinkAvailable=provider
  ? !!weaponLinkB3ProviderValueD(provider,'uplinkAvailable',m,now,r)
  : m.dlAlive===true;
const downlinkAvailable=provider
  ? !!weaponLinkB3ProviderValueD(provider,'downlinkAvailable',m,now,r)
  : (!shipEquipmentOfflineV1()&&!emconActive);
// ... inside getUplink only:
const raw=explicitTrack===undefined
  ? (provider
      ? weaponLinkB3ProviderValueD(provider,'track',r.trackId,m,now)
      : (r.trackId!=null?tracks.get(r.trackId):null))
  : explicitTrack;
```

For M-22, downlink is always false. Uplink is true only while the assigned
3R90/M-22 fire-control resource and the radio-correction path are valid. This
resource accounting does not assert that 3R90 is the physical correction
transmitter.
The returned track object is copied from a combat-system observation and must
contain no truth object reference.  The provider is not allowed to call
`truthObjectForTrackV27`.

Regression gate: with `_weaponLinkProviderD == null`, packet bytes, history
hash, sequence counters, link RNG, B1 mirror and all existing link fixtures
must be identical.

## 4. SARH profile/provider seam

### 4.1 Provider contract

Do not alias 3R90 Orekh/OP-3 (legacy runtime prefix `MR90`) to
`SPG62_ILLUMINATORS`. Add:

```js
function _sarhProfileFor(m){return m?._sarhProviderD?.profile??SAM_SARH_RF_PROFILE;}
function _sarhProviderFor(m){return m?._sarhProviderD??null;}
```

The optional provider owns only transmitter-side installation state:

```text
profile                         immutable RF/seeker profile
assignedIlluminator(m)          3R90 descriptor or null
illuminatorWorldState(m, ill)   world x/y, z m, vx/vy world-speed, vz m/s
illuminationAvailable(m, cue, ill) boolean; exact equipment/EMCON/channel gate
mountGain(m, ill, reflector)    physical TX mask/servo gain, 0..1
boresight(m, ill)               {az, el} in world radians
```

The common echo loop may pass a physical reflector to `mountGain` because it
is still inside RF synthesis.  Neither that reflector nor its debug identity
may cross into the measurement DTO, association, EKF or guidance.

Fallback helpers must retain the current SPG-62 expressions exactly.  In
particular, provider absence uses:

```js
SPG62_ILLUMINATORS.find(...)
!emconActive && spg62ServoMount(ill.id)?.emitting
SPG62_ENGAGEMENT_STATE.get(m.assignedTargetId)?.illId===ill.id
spg62Quality(...)
spg62ServoBoresight(...)
```

Provider presence must never fall back to SPG-62 when it returns null/false.
That distinction is why `provider ? provider.method(...) : legacy` is required
instead of `provider?.method(...) ?? legacy`.

### 4.2 Parameterize the complete RF chain

Merely changing `buildNavalSarhEchoPoolLegacyU4A` is insufficient.  The
following functions currently read global `SAM_SARH_RF_PROFILE` and must use
the missile profile (or an explicitly passed `p`):

```text
_sarhNormalizedBistaticPowerLegacyU4A
_sarhNormalizedBistaticPower
_sarhReflectorBistaticRcsM2
_sarhReceiverBeamGain
_sarhIlluminatorBeamGain
buildNavalSarhEchoPoolLegacyU4A
_sarhEchoesUnresolvedLegacyU4A / _sarhEchoesUnresolved
_sarhClusterEchoesLegacyU4A / _sarhClusterEchoes
_sarhMonopulseMeasurementLegacyU4A / _sarhMonopulseMeasurement
_sarhBuildMeasurementSetLegacyU4A / _sarhBuildMeasurementSet
_sarhClampCov / _sarhEkfPredict / _sarhModeGates
_sarhAssociateMeasurements / _sarhEkfUpdate
_sarhServoCue / _sarhStoreDiagnostics
_sarhUpdateStateMachineLegacyU4C / _sarhUpdateStateMachine
_v1UpdateSarhMeasurementCore
```

Pass `p` down the call tree rather than putting it in a mutable global.
`_v1UpdateSarhMeasurementCore` begins with
`const p=_sarhProfileFor(m)` and is the root owner.

The U4 ACTIVE wrappers also hardcode the SM-2 profile.  Extend their signatures
with a default so existing callers remain equivalent:

```js
function seekerU4SarhBistaticPowerA(...args,p=SAM_SARH_RF_PROFILE){...}
function seekerU4SarhUnresolvedA(a,b,p=SAM_SARH_RF_PROFILE){...}
```

Because a rest-parameter plus trailing parameter is invalid JavaScript, the
actual bistatic signature must remain explicit:

```js
function seekerU4SarhBistaticPowerA(rcsM2,txRangeKm,rxRangeKm,
  txGain=1,rxGain=1,txLosQ=1,rxLosQ=1,envQ=1,p=SAM_SARH_RF_PROFILE){...}
```

Forward the same `p` to legacy/common comparison so the default U4 equality
audit remains meaningful.  `seekerU4SarhStateC` already accepts `p`.

`hasIll` in `_v1UpdateSarhMeasurementCore` must call the exact provider gate:

```js
const ill=_sarhAssignedIlluminator(m);
const provider=_sarhProviderFor(m);
const hasIll=provider
  ? !!provider.illuminationAvailable(m,cueTrack,ill)
  : (!!cueTrack&&(m._illuminatorId!=null)&&m.sarhAlive===true&&!emconActive);
```

The M-22 SARH profile is a separate immutable object with provenance
`PUBLIC_ARCHITECTURE+ANALOG_9M38M1+SIM_TUNED_RF`.  Published material supports
SARH/PN and radio correction, not production RF gains/beamwidths.  All RF,
gate, noise, servo, SNR and timing numbers remain `SIM_TUNED`; the M1 manual's
about 0.6 s capture confirmation may be an explicitly labelled analog anchor,
not a claimed early naval value.

Regression gate: default SM-2 echo values, U4 power/unresolved mismatch counts,
measurement RNG state, selected cell, EKF bytes and state-machine transitions
must match SOV_C for representative SEARCH/ACQUIRE/TRACK/COAST cases.

## 5. PN-only terminal authority

`computeGuidanceAccelV1` currently adds APN in transition/terminal and ZEM in
terminal/endgame.  Guard only those two additions:

```diff
 const pn = computeTruePN3D(m,targetState,N);
+const pnOnly = prof.guidanceLaw==='PN_ONLY';
 let apn={ax:0,ay:0,az:0};
-if(phase==='TERMINAL'||phase==='TRANSITION'||phase==='ENDGAME')
+if(!pnOnly&&(phase==='TERMINAL'||phase==='TRANSITION'||phase==='ENDGAME'))
   apn=computeAPNCorrectionV1(...);
 let zem={ax:0,ay:0,az:0,predictedCPA:0,predictedCPATime:0};
-if(phase==='TERMINAL'||phase==='ENDGAME')
+if(!pnOnly&&(phase==='TERMINAL'||phase==='ENDGAME'))
   zem=computeZEMCorrectionV1(...);
```

Do not set gains to zero as the only guard: the code path and diagnostic state
must explicitly state `PN_ONLY`, and APN/ZEM functions must not be called.

In `applyGuidanceKernelV1ToLegacyRates`, a profile with
`terminalAuthority==='SARH_CAPTURE'` switches precision guidance based on the
actual source, not a fixed range alone:

```js
const sarhCaptured=prof.terminalAuthority==='SARH_CAPTURE' &&
  ts.source==='SARH_RF_EKF' && ts.canAcquireAuthority!==false;
const inTerm=sarhCaptured || ts.rangeKm<=termRange;
const inTrans=!inTerm && ts.rangeKm<=termRange*1.6;
const phaseOverride=sarhCaptured
  ? (ts.rangeKm<=(prof.endgameRangeKm??2.4)?'ENDGAME':'TERMINAL')
  : null;
const a=computeGuidanceAccelV1(m,ts,dt,phaseOverride);
```

Before SARH capture, the existing observed radio-correction track remains the
midcourse source and the legacy commanded-rate/trajectory path owns steering.
After capture, only seeker-EKF `SARH_RF_EKF` can trigger M-22 terminal PN.
Do not treat `DL_TRACK` distance alone as terminal authority.

`initializeMissileV1` already enables Kappa only for the three explicit
Standard Missile IDs.  Keep 9M38 outside that list and add a regression test
that `_wip79KappaActive`, APN and ZEM call counters remain zero for a complete
9M38 intercept.

## 6. Fuze and fragment-warhead binding

Add `9M38_TDD_SIM_D` as its own immutable deterministic signal-integration
profile.  It may reuse the common deterministic fuze algorithm but not a
Mk45/ESSM identity.  Numerical beam, signal, processing-delay, clutter and
detection-radius fields are `SIM_TUNED`; the 70 kg total warhead mass is public.

Extend, without changing existing branches:

```js
function samFuzeSignalAppliesA(m){
  return !!m&&m.guidanceCore==='v1'&&[
    'SM2MR_BLKIIIA_SIM','SM2ER_BLKIV_SIM','SM6_BLKIA_SIM',
    'ESSM_BLK2_SIM','9M38_URAGAN_EARLY_SIM'
  ].includes(m._v1Profile?.id);
}
```

Add the M-22 case before the generic fallback in both
`_wip143FuzeParamsForMissile` and `_wip143FuzeDetectRadiusM`.

Add a separate `INTERCEPT_FRAGMENT_WARHEADS.M22_9M38` entry.  Required
provenance split:

```text
publicWarheadMassKg = 70             PUBLIC_TECHNICAL_EARLY_9M38
explosiveMassKg                        PUBLIC_UNKNOWN -> SIM_TUNED proxy
driven/fragment mass/count/cone        PUBLIC_UNKNOWN -> SIM_TUNED
explosive type/Gurney velocity         PUBLIC_UNKNOWN -> SIM_TUNED
```

Do not call the whole 70 kg explosive.  Add `M22_9M38` to the fragment branch
in `computeInterceptPk`:

```diff
-if(weaponType==='SM2'||weaponType==='ESSM'||weaponType==='RAM'){
+if(weaponType==='SM2'||weaponType==='ESSM'||weaponType==='RAM'||weaponType==='M22_9M38'){
```

The live interceptor must set `_interceptWarheadKeyD:'M22_9M38'`.  Replace the
two legacy `m.isESSM?'ESSM':'SM2'` weapon-key selections with:

```js
const weaponType=m._interceptWarheadKeyD??(m.isESSM?'ESSM':'SM2');
```

This optional override keeps all existing entities on the original keys.

## 7. Presentation adapter

`wip148MissileRenderState` currently classifies every non-ESSM missile as an
SM-2.  Read entity-owned presentation overrides first:

```js
const weaponType=String(m._renderWeaponTypeD??(
  m.isESSM?'ESSM':(m.isSM6?'SM6':(m.isSM2ER?'SM2ER':'SM2'))));
const kind=String(m._renderKindD??(m.isESSM?'ESSM':'SM2'));
```

Return `kind` and leave profile/dimensions sourced from `_v1Profile`.  A 9M38
entity sets:

```js
_renderKindD:'M22', _renderWeaponTypeD:'M22_9M38',
_visualProfileId:'9M38_URAGAN_EARLY_SIM'
```

`buildMissileMesh` then handles that profile ID with the shared 9M38 asset.
Presentation code must never mutate the launcher, 3R90, missile, link, RNG,
or seeker state.

## 8. Builder anchor order

Apply in this dependency order, failing if any exact anchor has count other
than one:

1. profile constants (`SAM_NAV_B1_PROFILES`, `SAM_LOFT_PROFILE_REGISTRY`,
   `SAM_6DOF_LITE_REGISTRY`, `SAM_MISSILE_PROFILES`);
2. link binding/provider helpers and `weaponLinkB3Init/Tick`;
3. SARH profile/provider and complete profile-parameter propagation, including
   U4 ACTIVE helpers;
4. PN-only and SARH-capture terminal authority;
5. fuze/warhead mapping;
6. read-only render classification/asset branch;
7. expose only diagnostic read-only snapshots needed by D tests.

Do not patch the packed HTML by loose regex.  Extract the canonical packed JS,
use exact-source anchors with occurrence counts, run `node --check`, rebuild,
extract again, and verify every intended anchor plus the absence of unresolved
placeholder IDs.

## 9. Narrow gates before combat

1. Existing DDG/CG link and SARH fixtures: byte-equivalent outputs/RNG.
2. M-22 link: measured-track packet only, no truth reference, no downlink.
3. Six 3R90 Orekh/OP-3 providers remain independent; missing/ambiguous equipment fails
   closed and never falls back to SPG-62.
4. SEARCH -> ACQUIRE -> TRACK is based on physical echoes; removing emission,
   LOS, mask, equipment power or EMCON prevents/loses track.
5. Radio-correction loss before capture coasts/expires; capture changes source
   to `SARH_RF_EKF` and activates PN-only.
6. APN/ZEM/Kappa invocation count is zero for 9M38 and unchanged for existing
   missiles.
7. 9M38 uses deterministic fuze signal integration and `M22_9M38` fragments.
8. Render snapshots are read-only and shared assets survive disposal of one
   instance.

Only after those gates should natural Harpoon/Kh-35U/Kh-32 defense and the
project-wide regression run.

## 10. High-risk hidden couplings

- U4 SARH power and resolution helpers currently read the global SM-2 profile;
  changing only the legacy function silently reintroduces SM-2 numbers.
- `gameFlightTerminationTickV48` has an explicit four-profile allowlist.  Decide
  explicitly whether 9M38 uses it, then add a SARH-specific test; do not let it
  inherit the ARH no-acquisition timeout.
- `wip14a8IsStandardMissile` and frozen Standard aero hashes must remain
  Standard-only.  Adding 9M38 there would apply Mk104 pressure corrections.
- Rail launch must not create `_vlsInCell`, call `consumeVlsCell`, or use a
  Mk41 origin.
- `allocateSARH`, SPG reservation maps and Aegis OODA are not generic 3R90
  APIs.  SOV_D must allocate its own channel and only hand the common sensor an
  immutable provider.
- A profile/provider method returning null/false is authoritative fail-closed;
  never use nullish-coalescing to an Aegis fallback when a provider exists.
