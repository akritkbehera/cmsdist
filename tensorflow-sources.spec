## INCLUDE tensorflow/version
# Consumer-only adapter changes; retain the LLVM/XLA producer source pins.
%define branch cms/v%{realversion}-xla-tf
%define tag 5fcadc25114a8ca98a2bb749bf37bbac54403210
### RPM external tensorflow-sources %{tf_version}
%define tf_repo_cache_prefix tensorflow
%define build_targets //tensorflow/tools/pip_package:wheel
BuildRequires: tensorflow-llvm xla-tf
## INCLUDE cpp-standard
## INCLUDE tensorflow/tensorflow-requires
## INCLUDE tensorflow/sources-build
