// Minimal HIP kernel with the same C-ABI shape as 1337-engine's kernels/fitq.cpp:
// opaque device buffers inside the C++ side, plain C entry points out.
#include <hip/hip_runtime.h>
#include <cstdint>

namespace {

constexpr int kMaxN = 1 << 24;

struct State {
	float *a = nullptr;
	float *b = nullptr;
	float *out = nullptr;
	int n = 0;
};

State g;

}  // namespace

__global__ void probe_add_kernel(const float* a, const float* b, float* out, int n) {
	int i = blockIdx.x * blockDim.x + threadIdx.x;
	if (i < n) out[i] = a[i] + b[i];
}

extern "C" int probe_add_init(int n) {
	if (g.a != nullptr) return -1;
	if (n <= 0 || n > kMaxN) return -2;
	if (hipMalloc(&g.a, (size_t)n * sizeof(float)) != hipSuccess) return -3;
	if (hipMalloc(&g.b, (size_t)n * sizeof(float)) != hipSuccess) return -4;
	if (hipMalloc(&g.out, (size_t)n * sizeof(float)) != hipSuccess) return -5;
	g.n = n;
	return 0;
}

// Upload a and b, launch, download out. Mirrors the full round trip.
extern "C" int probe_add_run(const float* a, const float* b, float* out) {
	const size_t bytes = (size_t)g.n * sizeof(float);
	if (hipMemcpy(g.a, a, bytes, hipMemcpyHostToDevice) != hipSuccess) return -10;
	if (hipMemcpy(g.b, b, bytes, hipMemcpyHostToDevice) != hipSuccess) return -11;
	probe_add_kernel<<<(g.n + 255) / 256, 256>>>(g.a, g.b, g.out, g.n);
	if (hipGetLastError() != hipSuccess) return -12;
	if (hipMemcpy(out, g.out, bytes, hipMemcpyDeviceToHost) != hipSuccess) return -13;
	return 0;
}

// Launch only, on already-resident data: the per-launch cost of the boundary.
extern "C" int probe_add_launch(int reps) {
	for (int i = 0; i < reps; ++i) {
		probe_add_kernel<<<(g.n + 255) / 256, 256>>>(g.a, g.b, g.out, g.n);
	}
	hipError_t e = hipDeviceSynchronize();
	return e == hipSuccess ? 0 : -20;
}

extern "C" int probe_add_shutdown() {
	int rc = 0;
	if (hipFree(g.a) != hipSuccess) rc = -21;
	if (hipFree(g.b) != hipSuccess) rc = -22;
	if (hipFree(g.out) != hipSuccess) rc = -23;
	g.a = g.b = g.out = nullptr;
	g.n = 0;
	return rc;
}

// The fitq.cpp call shape: raw device pointers, a stream handle, an out-param error.
extern "C" int probe_dev_add(void* stream, const float* a, const float* b, float* out, int n, int* err) {
	probe_add_kernel<<<(n + 255) / 256, 256, 0, (hipStream_t)stream>>>(a, b, out, n);
	hipError_t e = hipGetLastError();
	if (err != nullptr) *err = (int)e;
	return e == hipSuccess ? 0 : -1;
}
