## INCLUDE tensorflow/compiler-version
### RPM external xla-tf %{tf_version}
BuildRequires: tensorflow-llvm eigen hwloc sqlite
Requires: tensorflow-llvm
%define use_llvm_tf 0
## INCLUDE tensorflow/xla-compiler-package

# The unified TensorFlow recipes call the LLVM package tensorflow-llvm.
export LLVM_TF_ROOT=${TENSORFLOW_LLVM_ROOT:?tensorflow-llvm build dependency is required}

# XLA's intrinsic compiler needs CMS Eigen, hwloc and SQLite.
echo "eigen_archive:${EIGEN_ROOT}" >> ${TF_CMS_EXTERNALS}
echo "hwloc:${HWLOC_ROOT}" >> ${TF_CMS_EXTERNALS}
echo "org_sqlite:${SQLITE_ROOT}" >> ${TF_CMS_EXTERNALS}
export TF_SYSTEM_LIBS=zlib,eigen_archive,hwloc,org_sqlite
./configure

# Match the TensorFlow wheel's Clang 23 workaround for Highway dispatch in
# XLA packing while keeping the x86-64-v2 baseline for this producer.
BAZEL_OPTS="$BAZEL_OPTS --per_file_copt=external/jpegxl/.*,external/com_google_highway/.*,external/highway/.*,external/xla/xla/packing[.]cc@-DHWY_COMPILE_ONLY_STATIC=1"
BAZEL_OPTS="$BAZEL_OPTS --host_per_file_copt=external/jpegxl/.*,external/com_google_highway/.*,external/highway/.*,external/xla/xla/packing[.]cc@-DHWY_COMPILE_ONLY_STATIC=1"
# Clang 23 can spend excessive time compiling XNNPACK's AVX-512 unary kernel.
%ifarch x86_64
BAZEL_OPTS="$BAZEL_OPTS --per_file_copt=external/XNNPACK/ynnpack/kernels/unary/x86_avx512[.]cc@-mtune=generic"
BAZEL_OPTS="$BAZEL_OPTS --host_per_file_copt=external/XNNPACK/ynnpack/kernels/unary/x86_avx512[.]cc@-mtune=generic"
%endif
BAZEL_OPTS="$BAZEL_OPTS --define=with_numa_support=true"

xla_tf_targets=%{_builddir}/xla-tf-targets.txt
bazel $(echo "$BAZEL_OPTS" | sed -e 's| build | cquery |') \
  'filter("^@+(xla//xla/|tsl//tsl/)", deps(//tensorflow/tools/pip_package:wheel))' \
  --output=label | cut -d' ' -f1 | grep -E '^@+(xla//xla/|tsl//tsl/)' | sort -u > "$xla_tf_targets"
test -s "$xla_tf_targets"
xla_tf_build_targets=$(tr '\n' ' ' < "$xla_tf_targets")
bazel $BAZEL_OPTS $xla_tf_build_targets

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
