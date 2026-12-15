// SOV_B — early Project 956 MR-710 Fregat-MA / Top Steer sensor integration.
//
// PUBLIC_SPEC_WIKIPEDIA_SECONDARY establishes the early MR-710 / Top Steer
// identity, its later replacement by MR-760 / Top Plate, and the published
// 230 km figure.  MODEL_REGISTRATION identifies the mechanically rotating,
// back-to-back curved reflector in viewer v9.1.  Every unpublic RF, scan and
// measurement value below is deliberately SIM_TUNED; none is fitted to a
// combat result.  The common anonymous RF echo -> noisy plot -> EKF path is
// retained, so the radar never hands a truth/entity id to the tracker.
const SOV_FREGAT_B_SPEC=deepFreezeShipProfileV48Wip09({
  schema:'AEGIS_SOV_FREGAT_SENSOR_B_1',
  modelId:'SOV_FREGAT_TOP_STEER_B',
  equipmentId:'MR_710_FREGAT_MA',
  system:'MR-710 Fregat-MA',
  nato:'Top Steer',
  role:'3D_AIR_SURFACE_SEARCH',
  band:'S',
  frequencyMHz:3000,
  instrumentRangeKm:230,
  publishedFighterRangeKm:230,
  publishedMissileRangeKm:50,
  trackCapacity:40,
  minimumRangeM:500,
  rpm:12,
  panelOffsetsRad:[0,Math.PI],
  horizontalBeamwidthDeg:3,
  elevationCenterDeg:9,
  elevationBeamwidthDeg:38,
  sampleRateHz:20,
  rangeResolutionM:180,
  rangeSigmaM:60,
  // SIM_TUNED integration contract: at the 230 km instrument edge the
  // angular 1-sigma position error remains inside TRACK-B's independent
  // 2.5 km physical sanity cap.  The former 0.35/0.8 degree draft produced
  // multi-kilometre vertical jumps and a fresh numbered track each sweep.
  // These are not published MR-710 accuracy figures and are not combat-fit.
  azSigmaDeg:.12,
  elSigmaDeg:.15,
  dopplerSigmaMps:12,
  snrReferenceRangeKm:105,
  snrReferenceRcsM2:1,
  clutterLeak01:.0012,
  receiverNoiseNorm:.05,
  pdHalfSnr:1,
  esmCompatibilityPower:1400,
  airframeEvidence:{
    minimumVerticalExtentM:1.1,
    minimumPlanformExtentM:2.5,
    missileToAirEvidenceCeiling:.20,
    provenance:'SIM_TUNED_MEASURED_ECHO_GEOMETRY__NO_TRUTH_CLASS_OR_ID'
  },
  sourceTags:{
    identity:'PUBLIC_SPEC_WIKIPEDIA_SECONDARY',
    instrumentRangeKm:'SIM_TUNED_CAPPED_TO_SECONDARY_PUBLISHED_FIGHTER_RANGE',
    publishedDetectionAndTrackCapacity:'PUBLIC_SPEC_WIKIPEDIA_SECONDARY',
    antennaGeometry:'MODEL_REGISTRATION_VIEWER_V9_1',
    band:'PUBLIC_FAMILY_ANALOG_EXACT_CARRIER_UNKNOWN',
    frequencyMHz:'SIM_TUNED_BAND_CENTRE',
    scanAndMeasurement:'SIM_TUNED_NOT_REAL_EQUIPMENT_SPEC',
    sensitivity:'SIM_TUNED_NOT_RESULT_FITTED'
  },
  citations:[
    'https://en.wikipedia.org/wiki/Sovremenny-class_destroyer',
    'Sovremenny_Reference_Viewer_v9_1.html / fregat_yaw'
  ]
});

let sovFregatSensorTemplateCacheB=null;
function sovFregatSensorTemplateB(){
  if(!sovFregatSensorTemplateCacheB){
    // COMPAT_REQUIRED: Observer C owns common EKF/revisit fields under the
    // historical spy1dv/bridgeMasterE keys.  They are bookkeeping defaults,
    // not an assertion that SPY or BridgeMaster hardware is installed.
    const base=JSON.parse(JSON.stringify(SHIP_SENSOR_MODEL_REGISTRY_V48_WIP09.DDG119_SENSOR_MODEL_V48_WIP09));
    base.id=SOV_FREGAT_B_SPEC.modelId;
    base.source='SOV_B_MR710_COMMON_OBSERVER_COMPATIBILITY';
    base.fregat=JSON.parse(JSON.stringify(SOV_FREGAT_B_SPEC));
    base.spy1dv={...base.spy1dv,trackRevisitAircraftS:2.5,surfaceTrackRevisitS:2.5};
    base.bridgeMasterE={...base.bridgeMasterE,surfaceVelSigmaInitMps:15};
    sovFregatSensorTemplateCacheB=deepFreezeShipProfileV48Wip09(base);
  }
  return sovFregatSensorTemplateCacheB;
}

function sovFregatRegistrationB(registration){
  return registration?.sensors?.find(q=>q.id==='fregat')??null;
}

function shipEmitterSovRegistryB(registration){
  const legacy=shipEmitterSovRegistryA(registration),fregat=sovFregatRegistrationB(registration);
  if(!fregat)throw Error('SOV_B_FREGAT_REGISTRATION_MISSING');
  const entries=legacy.entries.map(q=>q.id!=='FREGAT'?q:{
    id:SOV_FREGAT_B_SPEC.equipmentId,order:q.order,category:'AIR_SEARCH',outputKind:'RADAR',
    physicalEmission:true,installed:true,active:true,enabledKey:'FREGAT',sensorKey:'fregat',
    hardpointKey:'fregat',mountKind:'PROFILE_HARDPOINT',bandMode:'FIXED',band:SOV_FREGAT_B_SPEC.band,
    frequencyMHz:SOV_FREGAT_B_SPEC.frequencyMHz,power:SOV_FREGAT_B_SPEC.esmCompatibilityPower,
    powerProvenance:'SIM_TUNED_LEGACY_GAME_COMPATIBILITY_UNIT_NOT_WATTS_OR_ERP',
    family:'MR-710 FREGAT-MA / TOP STEER',emitterClass:'SEARCH_RADAR',rotorKey:'FREGAT',
    beamwidthDeg:SOV_FREGAT_B_SPEC.horizontalBeamwidthDeg,beamwidthProvenance:'SIM_TUNED',
    rpmField:'rpm',double:true,system:SOV_FREGAT_B_SPEC.system,nato:SOV_FREGAT_B_SPEC.nato,
    // Passive receivers retain the measured 5 s scan fingerprint, but do not
    // gate reception on the instantaneous main-lobe bearing.  This represents
    // detectable side/back-lobe energy and prevents one physical rotating set
    // from fragmenting into a new anonymous ESM contact at every illumination.
    // It affects passive presentation only; the active radar beam below still
    // uses its real rotating azimuth and 3 degree search beam.
    passiveEsmAzimuthMode:'SCAN_FINGERPRINT_SIDELOBE_OMNI',
    passiveEsmAzimuthProvenance:'SIM_TUNED_PASSIVE_RECEIVER_COMPATIBILITY',
    // The raw angular sample still uses the common receiver noise.  Its
    // reported covariance also carries unresolved sidelobe/multipath bias so
    // ESM_A does not over-trust each sample and split one rotating set after
    // an otherwise valid three-sigma excursion.
    passiveEsmCovarianceScale:2,
    passiveEsmCovarianceProvenance:'SIM_TUNED_SIDELOBE_AND_MULTIPATH_UNCERTAINTY',
    role:'3D_AIR_SURFACE_SEARCH',hardpointM:{x:fregat.simPosM[0],y:fregat.simPosM[1],z:fregat.simPosM[2]},
    confidence:'MODEL_GEOMETRY_HIGH__EXACT_RF_PARAMETERS_SIM_TUNED',
    provenance:'PUBLIC_SPEC_WIKIPEDIA_SECONDARY_PLUS_MODEL_REGISTRATION_VIEWER_V9_1'
  });
  return {schema:'AEGIS_SHIP_EMITTER_EQUIPMENT_A_1',registryId:'SOV956_EARLY_MR710_EMITTERS_B',profileId:'SOVREMENNY_956',
    physicalEmission:true,categories:SHIP_EMITTER_CATEGORIES_A,consumerIds:['AIR_SEARCH_VOLUME'],
    consumerBindings:emconConsumerBindingsForProfileB('SOVREMENNY_956'),entries,
    mutableStateOwner:'ShipRuntime.observerC',outputContract:'AEGIS_RECEIVER_EW_F_1_LEGACY_EXACT',
    provenance:'SOV_B_ONLY_MR710_ACTIVE__ALL_OTHER_SOV_A_REGISTRATIONS_REMAIN_INACTIVE'};
}

function sovHasFregatSensorB(r){
  return sovHullA(r)&&resolveShipProfile(r.profileId)?.sensors?.modelId===SOV_FREGAT_B_SPEC.modelId;
}

function sovFregatAirframeEvidenceB(evidence,spec){
  const f=evidence?.features,cfg=spec.airframeEvidence;
  if(!f||evidence.candidateDomain!=='AIR'||Number(f.verticalM)<cfg.minimumVerticalExtentM||Math.max(Number(f.alongM)||0,Number(f.crossM)||0)<cfg.minimumPlanformExtentM)return evidence;
  // The common echo processor already measures apparent vertical/planform
  // extent.  Use only those receiver outputs to keep a resolved airframe from
  // being labelled as a compact missile merely because both exceed 170 m/s.
  // No reflector kind, entity id, profile id or hidden position is consumed.
  return {...evidence,missile:Math.min(Number(evidence.missile)||0,(Number(evidence.air)||0)*cfg.missileToAirEvidenceCeiling),features:{...f}};
}

// SOV_B keeps the Project 956 NPC non-combatant, but the installed search
// radar must still be operable through the same master-EMCON state as every
// other physical emitter. This narrow port deliberately accepts NAV and
// master EMCON only; MODE/TRACK/IDENTITY/FIRE/network remain unavailable.
function sovFleetCommandB(r,c){
  if(c?.action==='NAV')return sovFleetNavA(r,c);
  if(!c||typeof c!=='object'||Array.isArray(c)||c.action!=='EMCON'||Object.keys(c).sort().join('|')!=='action|enabled'||typeof c.enabled!=='boolean')return {ok:false,reason:'SOV_NAV_EMCON_ONLY'};
  if(shipSurvivalB(r).snapshot().lost||shipEquipmentOfflineV1(r))return {ok:false,reason:'SHIP_EQUIPMENT_OFFLINE'};
  const result=electronicCommandF(r.entityId,{emcon:c.enabled});
  const op=fleetOwnerOperatorG(r);op.revision++;op.lastResult=result.ok?'MR-710 '+(c.enabled?'방사 중지':'방사 재개'):(result.reason??'명령 거부');
  fleetUpdateUiG(true);return result;
}

function observerFregatStepB(r,dt){
  const o=observerC(r),spec=o.model?.fregat,hp=o.profile.geometry.hardpoints.fregat;
  if(!spec||!hp||!o.enabled.FREGAT)return;
  const health=observerHealthC(r,hp.name)*(shipSystemDamageB(r,'MAST')>=80?0:1);
  if(!emconConsumerAllowsB(r,'AIR_SEARCH_VOLUME')||health<=.08)return;
  const period=1/spec.sampleRateHz;
  o.fregatAccumulator=(o.fregatAccumulator??0)+dt;
  while(o.fregatAccumulator+1e-12>=period){
    o.fregatAccumulator-=period;
    const old=o.rotors.FREGAT??0,advance=spec.rpm/60*TAU*period;
    o.rotors.FREGAT=angNorm(old+advance);
    const receiver=observerMountC(r,hp);
    for(const offset of spec.panelOffsetsRad){
      const az=angNorm(r.navigation.heading+old+offset+advance*.5);
      const plots=observerExtractC(r,{radarId:'MR710_FREGAT_MA',band:spec.band,receiver,
        beamAz:az,beamEl:deg(spec.elevationCenterDeg),
        beamHalfAzRad:advance*.5+deg(spec.horizontalBeamwidthDeg*.5),beamHalfElRad:deg(spec.elevationBeamwidthDeg*.5),
        maxRangeKm:spec.instrumentRangeKm,minRangeM:spec.minimumRangeM,rangeResolutionM:spec.rangeResolutionM,
        seaAzimuthCells:3,seaRangeCells:7,maxDistributedEchoes:0,health,
        snrReferenceRangeKm:spec.snrReferenceRangeKm,snrReferenceRcsM2:spec.snrReferenceRcsM2,
        clutterLeak01:spec.clutterLeak01,receiverNoiseNorm:spec.receiverNoiseNorm,pdHalfSnr:spec.pdHalfSnr,
        rangeSigmaM:spec.rangeSigmaM,azSigmaDeg:spec.azSigmaDeg,elSigmaDeg:spec.elSigmaDeg,
        dopplerSigmaMps:spec.dopplerSigmaMps,rngState:o.rng.FREGAT},
        {source:'MR710_FREGAT_MA',surfaceOnly:false,surfaceBiased:true,elevationObservable:true,center:hp})
        .map(plot=>plot.surfaceReferenceZM?plot:{...plot,domainEvidence:sovFregatAirframeEvidenceB(plot.domainEvidence,spec)});
      observerAcceptPlotsC(r,plots,{initiationLimit:spec.trackCapacity,initiationFamily:'MR710_FREGAT_MA'});
    }
    o.fregatDwells=(o.fregatDwells??0)+2;
  }
}

function sovBSnapshotB(id='SHIP_SCENARIO_ENEMY_A'){
  const r=ENGAGEMENT_RUNTIME.ships.get(String(id));if(!r||!sovHasFregatSensorB(r))return null;
  const o=observerC(r),binding=emconResolveConsumerBindingB(r,'AIR_SEARCH_VOLUME'),decision=emconConsumerDecisionB(r,'AIR_SEARCH_VOLUME');
  return {schema:'AEGIS_SOV_B_SNAPSHOT_1',ownerEntityId:r.entityId,profileId:r.profileId,profileRevision:resolveShipProfile(r.profileId).revision,
    sensor:JSON.parse(JSON.stringify(SOV_FREGAT_B_SPEC)),enabled:!!o.enabled.FREGAT,angleRad:o.rotors.FREGAT??0,dwells:o.fregatDwells??0,
    emcon:o.emcon,binding:{consumerId:binding.consumerId,equipmentId:binding.equipmentId,ok:binding.ok,reason:binding.reason},
    decision:{allowed:decision.allowed,emissionActive:decision.emissionActive,reason:decision.reason},
    tracks:[...o.tracks.values()].map(tr=>observerTrackViewC(tr,r)),stats:{...o.stats},history:o.history.slice(-16).map(q=>({...q})),
    weaponsInstalled:false,truthFieldsExposed:false};
}

window.__SOV_B__=Object.freeze({
  schema:'AEGIS_SOV_SENSOR_B_1',spec:()=>JSON.parse(JSON.stringify(SOV_FREGAT_B_SPEC)),
  snapshot:sovBSnapshotB,
  profile:()=>resolveShipProfile('SOVREMENNY_956'),
  emitters:()=>shipEmitterRegistryA({profileId:'SOVREMENNY_956'}),
  sourceAudit:()=>({identity:'MR-710 Fregat-MA',nato:'Top Steer',laterReplacementExcluded:'MR-760 / Top Plate',
    modelNode:'fregat_yaw',modelShape:'BACK_TO_BACK_CURVED_REFLECTORS',truthToTracker:false})
});
