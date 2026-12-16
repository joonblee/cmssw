source /cvmfs/cms.cern.ch/cmsset_default.sh
eval "$(scram runtime -sh)"
export RIVET_ANALYSIS_PATH="$PWD${RIVET_ANALYSIS_PATH:+:$RIVET_ANALYSIS_PATH}"
