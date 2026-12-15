## INCLUDE tensorflow/version
# Consumer-only adapter changes; retain the LLVM/XLA producer source pins.
%define branch cms/v%{realversion}-xla-tf
%define tag c7b3d4fdec9ed399df5cfb1559a8c7970470269d
### RPM external tensorflow-sources %{tf_version}
%define tf_repo_cache_prefix tensorflow
%define build_targets //tensorflow/tools/pip_package:wheel
BuildRequires: tensorflow-llvm xla-tf
## INCLUDE cpp-standard
## INCLUDE tensorflow/tensorflow-requires
## INCLUDE tensorflow/sources-build
