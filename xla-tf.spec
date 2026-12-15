## INCLUDE tensorflow/compiler-version
### RPM external xla-tf %{tf_version}
BuildRequires: llvm-tf eigen hwloc sqlite
Requires: llvm-tf
%define use_llvm_tf 1
## INCLUDE tensorflow/compiler-package

# XLA's intrinsic compiler needs CMS Eigen. Refresh the configure-generated
# Bazel action environment after adding this package-specific system library.
echo "eigen_archive:${EIGEN_ROOT}" >> ${TF_CMS_EXTERNALS}
echo "hwloc:${HWLOC_ROOT}" >> ${TF_CMS_EXTERNALS}
echo "org_sqlite:${SQLITE_ROOT}" >> ${TF_CMS_EXTERNALS}
export TF_SYSTEM_LIBS=zlib,eigen_archive,hwloc,org_sqlite
./configure

# Match the TensorFlow wheel's Clang 23 workaround for Highway dispatch in
# XLA packing while keeping the x86-64-v2 baseline for the package.
BAZEL_OPTS="$BAZEL_OPTS --per_file_copt=external/jpegxl/.*,external/com_google_highway/.*,external/highway/.*,external/xla/xla/packing[.]cc@-DHWY_COMPILE_ONLY_STATIC=1"
BAZEL_OPTS="$BAZEL_OPTS --host_per_file_copt=external/jpegxl/.*,external/com_google_highway/.*,external/highway/.*,external/xla/xla/packing[.]cc@-DHWY_COMPILE_ONLY_STATIC=1"
# Clang 23 can spend unbounded time on XNNPACK's AVX-512 unary kernel under
# x86-64-v2 tuning; keep the ISA and optimization level but tune generically.
%ifarch x86_64
BAZEL_OPTS="$BAZEL_OPTS --per_file_copt=external/XNNPACK/ynnpack/kernels/unary/x86_avx512[.]cc@-mtune=generic"
BAZEL_OPTS="$BAZEL_OPTS --host_per_file_copt=external/XNNPACK/ynnpack/kernels/unary/x86_avx512[.]cc@-mtune=generic"
%endif
# Match TensorFlow's NUMA setting so the CMS hwloc BUILD links libhwloc.
BAZEL_OPTS="$BAZEL_OPTS --define=with_numa_support=true"

# These production libraries cover TensorFlow's CPU compiler, HLO and PJRT entry points.
bazel $BAZEL_OPTS \
  @xla//xla/hlo/ir:hlo \
  @xla//xla/service:service \
  @xla//xla/service/cpu:cpu_compiler \
  @xla//xla/service/cpu:cpu_executable \
  @xla//xla/pjrt:pjrt_client

%install
mkdir -p %{i}/include %{i}/lib %{i}/share/xla-tf
for source in third_party/xla/xla third_party/xla/third_party/tsl/tsl; do
  (cd "$(dirname "${source}")"; find "$(basename "${source}")" -type f \
    \( -name '*.h' -o -name '*.inc' -o -name '*.def' \) \
    -exec cp --parents -p '{}' %{i}/include/ \;)
done
for repository in xla tsl; do
  generated=bazel-bin/external/${repository}
  if [ -d "${generated}" ]; then
    (cd "${generated}"; find . -type f \
      \( -name '*.h' -o -name '*.inc' -o -name '*.def' \) \
      -exec cp --parents -p '{}' %{i}/include/ \;)
    (cd "${generated}"; find . -type f \
      \( -name 'lib*.a' -o -name 'lib*.lo' \) \
      -exec cp --parents -p '{}' %{i}/lib/ \;)
  fi
done
test -s %{i}/lib/xla/hlo/ir/libhlo.pic.a
test -s %{i}/lib/xla/service/cpu/libcpu_compiler.pic.a
find %{i}/lib -type f \( -name '*.a' -o -name '*.lo' \) | sort > %{i}/share/xla-tf/archives.txt
echo "%{tag}" > %{i}/share/xla-tf/tensorflow-source-commit.txt
