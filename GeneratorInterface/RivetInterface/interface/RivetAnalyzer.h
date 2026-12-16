#ifndef GeneratorInterface_RivetInterface_RivetAnalyzer
#define GeneratorInterface_RivetInterface_RivetAnalyzer

#include "FWCore/Framework/interface/one/EDAnalyzer.h"
#include "Rivet/AnalysisHandler.hh"

//DQM services
#include "DQMServices/Core/interface/DQMStore.h"

#include "SimDataFormats/GeneratorProducts/interface/HepMC3Product.h"
#include "SimDataFormats/GeneratorProducts/interface/GenEventInfoProduct.h"
#include "SimDataFormats/GeneratorProducts/interface/LHEEventProduct.h"
#include "SimDataFormats/GeneratorProducts/interface/GenLumiInfoHeader.h"
#include "SimDataFormats/GeneratorProducts/interface/LHERunInfoProduct.h"

#include "Rivet/Tools/RivetYODA.hh"
//#include "YODA/ROOTCnv.h"

#include <vector>
#include <set>
#include <string>
#include <utility>

class RivetAnalyzer : public edm::one::EDAnalyzer<edm::one::WatchRuns, edm::one::SharedResources> {
public:
  RivetAnalyzer(const edm::ParameterSet &);

  ~RivetAnalyzer() override;

  void beginJob() override;

  void endJob() override;

  void analyze(const edm::Event &, const edm::EventSetup &) override;

  void beginRun(const edm::Run &, const edm::EventSetup &) override;

  void endRun(const edm::Run &, const edm::EventSetup &) override;

private:
  edm::EDGetTokenT<edm::HepMC3Product> _hepmcCollection;
  bool _useLHEweights;
  bool _nominalGenOnly;
  std::set<std::string> _keepLHE;
  std::string _expectedHeader;
  bool _requireAnalyses;
  double _weightCap;
  double _NLOSmearing;
  bool _setIgnoreBeams;
  bool _skipMultiWeights;
  std::string _selectMultiWeights;
  std::string _deselectMultiWeights;
  std::string _setNominalWeightName;
  edm::EDGetTokenT<GenLumiInfoHeader> _genLumiInfoToken;
  std::vector<edm::InputTag> _lheLabels;
  std::vector<edm::EDGetTokenT<LHEEventProduct>> _lheEventTokens;
  std::vector<edm::EDGetTokenT<LHERunInfoProduct>> _lheRunTokens;
  bool _runHasEvents = false;
  bool _metadataHeadersInitialized = false;
  std::vector<std::pair<std::string, std::string>> _metadataHeaders;
  std::vector<std::string> _lheWeightIds;
  std::vector<std::string> _generatorWeightNames;
  std::vector<std::string> _generatorOriginalNames;
  std::string _weightMetadataFile;
  std::string _selectedLHELabel;
  bool _allowMissingLHEWeights;
  bool _preserveVariationRate;
  bool _hasLHEWeights = false;
  double _nominalXsection = 0.;
  std::unique_ptr<Rivet::AnalysisHandler> _analysisHandler;
  bool _isFirstEvent;
  std::string _outFileName;
  std::vector<std::string> _analysisNames;
  bool _doFinalize;
  const edm::InputTag _lheLabel;
  double _xsection;
  std::vector<std::string> _lheWeightNames;
  std::vector<std::string> _cleanedWeightNames;
  std::shared_ptr<HepMC3::GenRunInfo> runinfo;
};

#endif
