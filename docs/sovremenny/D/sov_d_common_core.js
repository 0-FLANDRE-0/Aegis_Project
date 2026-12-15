/*
 * SOV_D common missile-core additions.
 *
 * This file is inserted before the accepted SOV_C implementation.  It only
 * declares profile factories and optional-provider helpers.  Exact edits to
 * existing registries/functions are owned by build.py so the no-provider
 * DDG/CG path can remain byte-for-byte the accepted SOV_C source.
 *
 * Provenance vocabulary:
 *   PUBLIC_TECHNICAL_EARLY_9M38  direct early-9M38 public technical value
 *   PUBLIC_SECONDARY_NAVAL       published M-22 naval-system description
 *   ANALOG_9M38M1                later-family manual, not an early naval value
 *   SIM_TUNED                    explicit game-model value, not public hardware
 */

const SOV_D_M22_COMMON_IDS_D=Object.freeze({
  missile:'9M38_URAGAN_EARLY_SIM',
  navigation:'M22_9M38_INS_D',
  loft:'M22_9M38_RAIL_DIRECT_D',
  sixDof:'M22_9M38_6DOF_LITE_D',
  fuze:'9M38_TDD_SIM_D',
  warhead:'M22_9M38',
  link:'STANDARD_INS_LINK_B3'
});

function sovDDeepFreezeCommonD(value){
  if(!value||typeof value!=='object'||Object.isFrozen(value))return value;
  for(const child of Object.values(value))sovDDeepFreezeCommonD(child);
  return Object.freeze(value);
}

function sovDIsM22MissileD(m){
  return m?._v1Profile?.id===SOV_D_M22_COMMON_IDS_D.missile||
    m?._visualProfileId===SOV_D_M22_COMMON_IDS_D.missile||
    m?._renderWeaponTypeD===SOV_D_M22_COMMON_IDS_D.warhead;
}

/*
 * The accepted common SAM body still contains several historical branches in
 * which "not ESSM" meant "Standard Missile".  A rail-launched 9M38 must not
 * inherit those SM-only energy/APN/ZEM policies.  These gates change only the
 * new profile; all pre-existing missiles retain their exact legacy path.
 */
function sovDLegacyAccelerationPredictionAllowedD(m){
  return !sovDIsM22MissileD(m)||m?._v1Profile?.guidanceLaw!=='PN_ONLY';
}
function sovDLegacyTruthCpaSteeringAllowedD(m){return !sovDIsM22MissileD(m);}
function sovDStandardMissileHeuristicsAllowedD(m){return !sovDIsM22MissileD(m);}

/*
 * Command-only low-altitude corridor for the rail-launched 9M38.
 *
 * The accepted common body has an ESSM-only predictive sea-clearance guard.
 * A 9M38 is neither ESSM nor a vertically launched Standard Missile, so its
 * five-degree rail release was immediately pulled down toward a shallow LOS
 * before the fins could hold a safe height.  This helper reads only the
 * missile's own navigation state and the observation-derived range already
 * consumed by guidance.  It changes a pitch-rate command floor; it never
 * writes position, velocity, target state, PN gain, thrust, or fin authority.
 *
 * The 25 m floor is the profile's published minimum engagement-altitude
 * anchor; the existing eight-metre launch-profile sea margin is added to keep
 * the prediction above that floor.  Look-ahead distance/time, gain, cap and
 * terminal release reuse values already present in the accepted command path.
 * Their use here is SIM_TUNED_COMMAND_ONLY, not production 9M38 autopilot data.
 */
function sovDM22SeaClearanceRateGuardD(m,rangeKm,dt){
  if(!(m?.guidanceCore==='v1'&&sovDIsM22MissileD(m))||m.vlsPhase)return null;
  const c=_samVlsControlConfig(m,false),own=samNavB1OwnState(m);
  const alt=own.posM.z,vz=own.velMps.z,r=Number.isFinite(rangeKm)?rangeKm:999;
  const v=Math.max(80,worldSpeedToMps(m.speed??0));
  const distanceLook=Math.max(0,Number(c.lookaheadM)||0)/v;
  const baseLook=clamp(Math.max(.35,Number(c.seaLookaheadS)||0,distanceLook),.35,1.35);
  const downV=Math.max(0,-vz);
  const look=clamp(Math.max(baseLook,.55+downV/140),baseLook,1.35);
  const prevNz=Math.min(0,m._samPrevNormalAccWorld?.z??0);
  const publicFloor=Math.max(0,Number(m._v1Profile?.publicEngagementAltitudeM?.min)||0);
  const margin=publicFloor+Math.max(0,Number(c.seaMarginM)||0);
  const projected=alt+vz*look+.5*prevNz*look*look-.5*G0*look*look;
  if(projected>=margin||r<=.20)return {active:false,projectedAltM:projected,
    marginM:margin,omegaFloor:0,lookaheadS:look};
  const reqVz=(margin-alt)/look-.5*prevNz*look+.5*G0*look;
  const reqPitch=Math.asin(clamp(reqVz/v,-.35,.55));
  const err=reqPitch-(m.velPitch??0);
  const omegaFloor=err>0?clamp(err*4.4,0,deg(58)):0;
  return {active:omegaFloor>0,projectedAltM:projected,marginM:margin,
    requiredPitch:reqPitch,omegaFloor,lookaheadS:look,downNormalMps2:prevNz,
    policy:'SIM_TUNED_COMMAND_ONLY'};
}

function sovDAccumulateFlightDistanceD(m,previous){
  if(!sovDIsM22MissileD(m)||!previous)return;
  const dx=worldToMeters((Number(m.x)||0)-(Number(previous.x)||0));
  const dy=worldToMeters((Number(m.y)||0)-(Number(previous.y)||0));
  const dz=(Number(m.z)||0)-(Number(previous.z)||0);
  const ds=Math.hypot(dx,dy,dz);
  if(Number.isFinite(ds))m._m22TravelM_D=Math.max(0,Number(m._m22TravelM_D)||0)+ds;
}
function sovDFuzeSafetyReadyD(m,profile=sovDM22FuzeProfileD()){
  if(!sovDIsM22MissileD(m))return true;
  const a=profile?.arming??{};
  if(a.enabled===false)return true;
  return (Number(m.life)||0)+1e-9>=Math.max(0,Number(a.minFlightTimeS)||0)&&
    (Number(m._m22TravelM_D)||0)+1e-6>=Math.max(0,Number(a.minTravelM)||0);
}
function sovDProximityFuzeArmingReadyD(m,profile,rangeKm,armingRangeKm){
  return Number.isFinite(rangeKm)&&rangeKm<Math.max(0,Number(armingRangeKm)||0)&&
    sovDFuzeSafetyReadyD(m,profile);
}

function sovDM22NavProfileD(){
  return sovDDeepFreezeCommonD({
    id:SOV_D_M22_COMMON_IDS_D.navigation,
    source:'SIM_TUNED',
    mode:'INS',
    initialPosErrorM:9,
    initialVelErrorMps:.14,
    accelBiasMps2:.0052,
    biasWalkMps3:.000022,
    accelNoiseMps2:.0021,
    gpsAid:false,
    note:'Game error-state coefficients; not published 9M38 navigation accuracy.'
  });
}

function sovDM22LoftProfileD(){
  return sovDDeepFreezeCommonD({
    id:SOV_D_M22_COMMON_IDS_D.loft,
    mode:'rail_direct',
    name:'M-22 rail launch / direct intercept',
    enabled:true,
    nominalRmaxKm:25,
    minRmaxKm:3.5,
    maxRmaxKm:30,
    urgency:{
      rangeFullKm:3.5,rangeZeroKm:25,tgoFullS:3,tgoZeroS:24,
      seaFullAltM:25,seaZeroAltM:400,diveStartMps:80,diveFullMps:350,
      closingStartMps:350,closingFullMps:1200
    },
    launch:{
      /* Rail release is already aligned; this is not a Mk 41 pitch-over. */
      initialPitchDeg:0,launchClearAltM:0,
      turnStartUrgentM:0,turnStartNormalM:0,turnStartLongM:0,
      attitudeUrgentM:0,attitudeNormalM:0,attitudeLongM:0,
      exitUrgentM:0,exitNormalM:0,exitLongM:0,
      directPitchFloorDeg:-12,trackPitchFloorDeg:-12,
      maxLaunchLoftPitchDeg:0,pitchCeilingDeg:75,
      minForwardUrgentMps:0,minForwardNormalMps:0,minForwardLongMps:0,
      maxVelPitchUrgentDeg:80,maxVelPitchNormalDeg:80,maxVelPitchLongDeg:80,
      headingToleranceDeg:180,pitchToleranceDeg:180,pitMinS:0,pitMaxS:0,
      lookaheadM:500,seaMarginM:8,seaLookaheadS:.55,
      hardRateCapDegS:120,commitRateCapDegS:100,
      hardGain:3,commitGain:2.5,
      hardRateUrgentDegS:120,hardRateNormalDegS:100,hardRateLongDegS:80,
      commitRateUrgentDegS:100,commitRateNormalDegS:80,commitRateLongDegS:65,
      hardGainUrgent:3,hardGainNormal:2.7,hardGainLong:2.3,
      commitGainUrgent:2.5,commitGainNormal:2.2,commitGainLong:1.9,
      controlUrgent:1,controlNormal:1,controlLong:1
    },
    loft:{
      /* Values deliberately disable the adaptive/B4 energy shelf. */
      minRangeFrac:2,fullRangeFrac:2,tgoMinS:999,tgoFullS:999,
      qMinPa:0,qOptLowPa:1,qOptHighPa:2,qTooHighPa:3,
      qLowFloor:1,qHighFloor:1,cruiseAltMinM:0,cruiseAltMaxM:0,
      maxPitchDeg:0,terminalBlendStartKm:12,terminalBlendFullKm:5,
      urgencySuppression:1,targetHighGain:0,targetLowGain:0
    },
    provenance:'PUBLIC_RANGE_ENVELOPE+SIM_TUNED_RAIL_CONTROL',
    note:'No Kappa, Dynamic-B4 shelf, or Mk41 vertical-launch transition.'
  });
}

function sovDM22SixDofProfileD(){
  return sovDDeepFreezeCommonD({
    id:SOV_D_M22_COMMON_IDS_D.sixDof,
    label:'9M38 early BODY-6DOF-LITE',
    enabled:true,
    /* 685 kg is an early-round public anchor. 5.50 m / 0.40 m are explicit
       9M38M1 family-geometry analogs; inertias are derived uniform-body
       working estimates, and all aero/servo terms are SIM_TUNED. */
    ixKgM2:13.7,iyKgM2:1734,izKgM2:1734,
    ixDryKgM2:7.5,iyDryKgM2:950,izDryKgM2:950,
    finAreaM2:.18,finMaxMidDeg:10,finMaxTermDeg:24,
    finRateMidDegS:85,finRateTermDegS:240,
    finCmdTauMidS:.22,finCmdTauTermS:.055,
    finFeedForwardScaleMid:.42,finFeedForwardScaleTerm:.42,
    finAccelKpMid:.20,finAccelKpTerm:.23,
    finAccelKiMid:.20,finAccelKiTerm:.24,
    finAccelIntLimit:.20,finAccelFeedbackTauS:.065,
    finAccelFeedbackQMinPa:6000,finBodyRateDampGain:.18,
    finBodyRateRefDegS:95,
    cnAlpha:12.5,cnDelta:8.5,normalForceAlpha:6.4,
    normalForceDelta:2.35,cmAlpha:-.78,cnBeta:-.78,
    cmDelta:1.82,cnDeltaMoment:1.82,cmQ:-34,cnR:-34,clP:-20,
    cdAlphaK:.082,cdDeltaK:.020,aspectRatio:2.7,oswaldEff:.76,
    maneuverDragScale:.36,maxAoaDeg:27,maxBetaDeg:24,
    structuralG:19,optimalManeuverG:17,gMinQ:1.2,
    gQminPa:4200,gQmaxPa:60000,qMomentSoftPa:105000,
    qForceSoftPa:125000,qForceSoftMin:.78,maxBodyRateDegS:155,
    launchAeroAuthority:1,terminalFullRangeKm:9,
    terminalFadeRangeKm:18,midcourseMomentScale:.64,
    terminalMomentScale:1.05,midcourseCnLimit:.95,
    terminalCnLimit:3.1,tvc:false,
    sourceClass:'PUBLIC_TECHNICAL_EARLY_9M38_MASS+PUBLIC_SECONDARY_19G_ANCHOR+ANALOG_9M38M1_GEOMETRY+DERIVED_INERTIA+SIM_TUNED_AERO_ACTUATOR',
    note:'Dedicated 9M38 tail-control model; no Standard-Missile coefficients or TVC.'
  });
}

function sovDM22FuzeProfileD(){
  return sovDDeepFreezeCommonD({
    id:SOV_D_M22_COMMON_IDS_D.fuze,
    sensorDomain:'RF_TDD',
    sourceClass:'ANALOG_9M38M1_PROXIMITY_FUZE_ARCHITECTURE+SIM_TUNED_SIGNAL_MODEL',
    sourceIds:['https://makware.ru/download/ZRK_BUK_raketa_9M38M1.pdf'],
    variantBinding:'9M38_EARLY_NAVAL_WORKING_PROFILE',
    directActionFuze:{enabled:true,sourceClass:'SIM_WORKING_ASSUMPTION_PUBLIC_DETAIL_UNRESOLVED'},
    armingRangeKm:1.8,
    detectionRadiusM:58,
    sensingRadiusM:58,
    arming:{enabled:true,minFlightTimeS:1.15,minTravelM:420},
    tddBeam:{enabled:true,polarCenterDeg:88,halfAngleDeg:42},
    detectionReliability:{
      enabled:true,model:'DETERMINISTIC_SIGNAL_QUALITY_INTEGRAL',
      /* The common deterministic signal integrator consumes these existing
         RF-quality fields; it does not draw a Bernoulli detection result. */
      basePd:.985,minPd:.84,maxPd:.999,rcsRefM2:.12,
      rcsExponent:.10,closureFloor:.94,closureRefMps:1500,
      rangeAware:true,fullPdRadiusFraction:.55,
      referenceRcsM2:1,referenceRangeM:40,threshold:1,
      accumulatePerSecond:8.5,decayPerSecond:5.5,
      minContinuousSignalS:.018
    },
    processingDelay:{enabled:true,delayS:.0035,baseDelayS:.0035,jitterS:0},
    seaClutter:{enabled:true,targetMaxAltM:60,missileMaxAltM:120,
      fullEffectAltM:22,falseTriggerRatePerSec:.025,
      seaStateMin:.7,seaStateMax:1.3,activeRangeMultiplier:1.5,
      minAltitudeM:20,fullAltitudeM:4,qualityFloor:.35,
      falseTriggerEnabled:true},
    cpa:{enabled:true,maxLookaheadS:.16},
    provenance:{
      architecture:'PUBLIC_PROXIMITY_FUZE_ARCHITECTURE',
      numbers:'SIM_TUNED_PUBLIC_UNKNOWN',
      detectionDecision:'DETERMINISTIC_SIGNAL_QUALITY_INTEGRAL'
    },
    selectionStatus:'SOV_D_INITIAL_PHYSICS_ANCHOR_NOT_HIT_RATE_TUNED',
    note:'All numerical TDD values are SIM_TUNED; detection remains deterministic and CPA-timed.'
  });
}

function sovDM22WarheadProfileD(){
  return sovDDeepFreezeCommonD({
    id:SOV_D_M22_COMMON_IDS_D.warhead,
    publicWarheadMassKg:70,
    /* Public sources do not provide the early round filler/fragment ledger. */
    explosiveMassKg:36,
    explosiveType:'SIM_TUNED_HE_PROXY',
    explosiveDensityGcm3:1.62,
    detonationVelocityMps:7900,
    gurneyDrivenMassKg:30,
    gurneyMps:2450,
    avgFragmentMassKg:.006,
    effectiveFragmentFraction:.62,
    coneHalfAngleDeg:32,
    provenance:{
      totalWarheadMass:'PUBLIC_TECHNICAL_EARLY_9M38',
      explosiveMass:'SIM_TUNED_PUBLIC_UNKNOWN',
      explosiveProperties:'SIM_TUNED_GENERIC_HE_PROXY',
      drivenMass:'SIM_TUNED_PUBLIC_UNKNOWN',
      fragmentMass:'SIM_TUNED_PUBLIC_UNKNOWN',
      focusedFieldGeometry:'SIM_TUNED_PUBLIC_UNKNOWN'
    }
  });
}

function sovDM22MissileProfileD(){
  return sovDDeepFreezeCommonD({
    id:SOV_D_M22_COMMON_IDS_D.missile,
    displayName:'9M38 (M-22 Uragan)',
    weaponVariant:'9M38_EARLY_NAVAL_SIM',
    sourceBasis:'PUBLIC_TECHNICAL_EARLY_9M38_PERFORMANCE+PUBLIC_SECONDARY_NAVAL+ANALOG_9M38M1_GEOMETRY_AND_TIMING+SIM_TUNED',
    sourceConfidence:'mixed',
    role:'NAVAL_AREA_AIR_DEFENSE_MEDIUM_RANGE',
    seekerType:'SARH',
    guidanceConcept:'PSEUDO_INERTIAL_RADIO_CORRECTION_PLUS_SARH_PN',
    guidanceLaw:'PN_ONLY',
    terminalAuthority:'SARH_CAPTURE',
    navProfileId:SOV_D_M22_COMMON_IDS_D.navigation,
    launchType:'MS196_SINGLE_RAIL',
    requiresIlluminator:true,
    loftProfileId:SOV_D_M22_COMMON_IDS_D.loft,
    sixDofProfileId:SOV_D_M22_COMMON_IDS_D.sixDof,
    fuzeProfileId:SOV_D_M22_COMMON_IDS_D.fuze,
    warheadProfileId:SOV_D_M22_COMMON_IDS_D.warhead,
    propulsionProfileId:'9M38_EARLY_DUAL_MODE_D',
    lengthM:5.50,visualLengthM:5.55,diameterM:.400,massKg:685,
    refAreaM2:Math.PI*.2*.2,publicControlSpanM:.860,
    publicWingSpanM:.702,publicWarheadMassKg:70,
    publicEngagementRangeKm:{min:3.5,normalMax:25,conditionalMax:30},
    publicEngagementAltitudeM:{min:25,maxLow:18000,maxHigh:20000},
    publicFlightSpeedMps:{publishedLow:850,publishedHigh:1000},
    flightSpeedProvenance:{publishedLow:'PUBLIC_TECHNICAL_EARLY_9M38',publishedHigh:'PUBLIC_SECONDARY_TECHNICAL_RANGE'},
    maximumManeuverGProvenance:'PUBLIC_SECONDARY_TECHNICAL_RANGE',
    effectiveRangeKmGameplay:25,maxFlightTimeS:65,
    terminalRangeKm:12,endgameRangeKm:2.4,
    basePN:3.5,terminalPN:4,apnGain:0,zemGain:0,zemMaxG:0,
    maxGSeaLevel:19,maxGHighAlt:12,finAuthority:1,tvcEnabled:false,
    fuzeDetectRadiusM:58,lethalRadiusM:38,missionKillRadiusM:75,
    autopilotLookaheadSec:.18,
    aero:{
      liftRefM2:.19,cdScale:1,inducedDragK:.06,
      dragModel:'COMMON_SIM_TUNED_MACH_CD_PLUS_DEDICATED_9M38_6DOF_CONTROL_AND_MANEUVER_DRAG'
    },
    propulsion:{
      model:'SINGLE_CHAMBER_DUAL_MODE_SOLID',motor:'9M38_EARLY_SIM',
      /* Public: about 15 s total and dual mode. Phase split, thrust and Isp
         below are SIM_TUNED physical anchors, not production motor data. */
      ispS:240,
      segments:[
        {name:'BOOST',reservoir:'sustain',durationS:3.2,thrustStartN:110000,thrustEndN:100000,ispS:236},
        {name:'SUSTAIN',reservoir:'sustain',durationS:10.8,thrustStartN:41000,thrustEndN:32000,ispS:242},
        {name:'TAILOFF',reservoir:'sustain',durationS:1,thrustStartN:10000,thrustEndN:0,ispS:242}
      ]
    },
    warhead:{
      model:'9M38_70KG_HE_FRAGMENTATION',designation:'9M38 70 kg warhead',
      sourceConfidence:'PUBLIC_TOTAL_MASS_SIM_TUNED_EFFECT'
    },
    notes:'Early 9M38 working profile. Midcourse radio correction, physical SARH capture and PN-only terminal guidance. No Kappa/B4/APN/ZEM.'
  });
}

function sovDWeaponLinkProviderD(m){return m?._weaponLinkProviderD??null;}
function sovDWeaponLinkProviderValueD(provider,key,...args){
  const value=provider?.[key];
  return typeof value==='function'?value(...args):value;
}

function sovDSarhProviderD(m){return m?._sarhProviderD??null;}
let SOV_D_M22_SARH_PROFILE_CACHE_D=null;
function sovDM22SarhRfProfileD(legacyProfile){
  if(SOV_D_M22_SARH_PROFILE_CACHE_D)return SOV_D_M22_SARH_PROFILE_CACHE_D;
  if(!legacyProfile||typeof legacyProfile!=='object')return null;
  // The measurement-native SARH equations are common. Published sources
  // establish architecture only; every inherited RF/gate/noise number stays
  // explicitly SIM_TUNED and is not production 3R90/9M38 equipment data.
  SOV_D_M22_SARH_PROFILE_CACHE_D=sovDDeepFreezeCommonD({
    ...legacyProfile,
    id:'M22_MR90_SARH_D',
    sourceBasis:'PUBLIC_ARCHITECTURE+ANALOG_9M38M1+SIM_TUNED_RF',
    rfBandTag:'H/I',
    rfBandTagProvenance:'PUBLIC_SECONDARY_WORKING_NOT_PRIMARY_RF_SPEC',
    equipmentBinding:'MR90_3R90_OREKH_PLUS_9M38_EARLY_WORKING_RECEIVER',
    captureTimingAnchor:'ANALOG_9M38M1_NOT_EARLY_NAVAL_EQUIPMENT_SPEC',
    numericalRfParameters:'SIM_TUNED_NOT_REAL_EQUIPMENT_SPEC'
  });
  return SOV_D_M22_SARH_PROFILE_CACHE_D;
}
function sovDSarhProfileD(m,legacyProfile){
  const provider=sovDSarhProviderD(m);
  if(!provider)return legacyProfile;
  if(provider.profile)return provider.profile;
  return provider.profileId==='M22_MR90_SARH_D'?sovDM22SarhRfProfileD(legacyProfile):null;
}

function sovDGuidanceLawIsPnOnlyD(profile){return profile?.guidanceLaw==='PN_ONLY';}
function sovDGuidanceAllowsApnD(profile,phase){
  return !sovDGuidanceLawIsPnOnlyD(profile)&&
    (phase==='TRANSITION'||phase==='TERMINAL'||phase==='ENDGAME');
}
function sovDGuidanceAllowsZemD(profile,phase){
  return !sovDGuidanceLawIsPnOnlyD(profile)&&
    (phase==='TERMINAL'||phase==='ENDGAME');
}
function sovDTerminalAuthorityD(profile,targetState,termRangeKm,endgameRangeKm){
  const rangeKm=Number(targetState?.rangeKm);
  const captureRequired=profile?.terminalAuthority==='SARH_CAPTURE';
  const sarhCaptured=captureRequired&&
    targetState?.source==='SARH_RF_EKF'&&targetState?.canAcquireAuthority!==false;
  const finite=Number.isFinite(rangeKm),term=Math.max(0,Number(termRangeKm)||0);
  return {
    captureRequired,
    sarhCaptured,
    // M-22 precision-PN authority is a receiver event, not a range event.
    // Before a physical 3R90 echo has produced SARH_RF_EKF capture, the
    // existing radio-correction/legacy steering path remains authoritative
    // even inside the nominal terminal-range metadata.
    inTerminal:captureRequired?sarhCaptured:(finite&&rangeKm<=term),
    inTransition:captureRequired?false:(!sarhCaptured&&finite&&rangeKm>term&&rangeKm<=term*1.6),
    phaseOverride:sarhCaptured?
      (rangeKm<=Math.max(0,Number(endgameRangeKm)||0)?'ENDGAME':'TERMINAL'):null
  };
}

function sovDFuzeSignalAppliesD(m){
  return !!m&&m.guidanceCore==='v1'&&sovDIsM22MissileD(m);
}
function sovDFuzeParamsD(m){return sovDIsM22MissileD(m)?sovDM22FuzeProfileD():null;}
function sovDFuzeDetectRadiusD(m){
  return sovDIsM22MissileD(m)?sovDM22FuzeProfileD().detectionRadiusM:null;
}
function sovDInterceptWeaponTypeD(m,legacyType){
  return m?._interceptWarheadKeyD??legacyType;
}
function sovDMissileRenderClassD(m,legacy){
  if(!sovDIsM22MissileD(m))return legacy;
  return {
    kind:String(m?._renderKindD??'M22'),
    weaponType:String(m?._renderWeaponTypeD??SOV_D_M22_COMMON_IDS_D.warhead),
    profileId:String(m?._visualProfileId??SOV_D_M22_COMMON_IDS_D.missile),
    displayName:String(m?._v1Profile?.displayName??'9M38 (M-22 Uragan)')
  };
}

function sovDCommonCoreContractAuditD(){
  const p=sovDM22MissileProfileD(),nav=sovDM22NavProfileD(),loft=sovDM22LoftProfileD(),
    six=sovDM22SixDofProfileD(),fuze=sovDM22FuzeProfileD(),warhead=sovDM22WarheadProfileD();
  const propS=p.propulsion.segments.reduce((n,q)=>n+q.durationS,0);
  const checks={
    ids:p.id===SOV_D_M22_COMMON_IDS_D.missile&&nav.id===p.navProfileId&&
      loft.id===p.loftProfileId&&six.id===p.sixDofProfileId&&
      fuze.id===p.fuzeProfileId&&warhead.id===p.warheadProfileId,
    publicMassAndFamilyDimensions:p.massKg===685&&p.lengthM===5.5&&p.diameterM===.4,
    visualEnvelope:p.visualLengthM===5.55&&p.publicControlSpanM===.86,
    burnTime:Math.abs(propS-15)<1e-12,
    dualMode:p.propulsion.model==='SINGLE_CHAMBER_DUAL_MODE_SOLID'&&p.propulsion.segments.length===3,
    pnOnly:p.guidanceLaw==='PN_ONLY'&&p.apnGain===0&&p.zemGain===0,
    noB4:loft.mode==='rail_direct',
    noTvc:six.tvc===false&&p.tvcEnabled===false,
    deterministicFuze:fuze.detectionReliability.model==='DETERMINISTIC_SIGNAL_QUALITY_INTEGRAL',
    publicMassSeparated:warhead.publicWarheadMassKg===70&&warhead.explosiveMassKg!==70
  };
  return {schema:'AEGIS_SOV_D_COMMON_CORE_CONTRACT_1',checks,
    pass:Object.values(checks).every(Boolean)};
}
