#pragma once
#include <array>
#include <cstdint>

// Known fixture manifest. Three primary draws, one neighbour, six foreground.
// There is no such automatic draw classifier for game frames.
struct LayerBranch {
    bool omit,miss;
    uint32_t original=0,observed=0,duplicated=0;
};

// The test executable and its private ReShade add-on share this object only
// while the moving test is active. No pointer values are persisted.
struct LayerTrace {
    using Row=std::array<uint32_t,9>;
    static_assert(sizeof(Row)==36);
    uint32_t thread{},total{};
    std::array<const void*,6> textures{};
    std::array<const void*,4> views{};
    const void* constant{};
    LayerBranch* branch{};
    ID3D11RenderTargetView* sideColour{};
    ID3D11DepthStencilView* sideDepth{};
    // One independent snapshot per synthetic update. No reads in the callback.
    static constexpr uint32_t Capacity=880;
    std::array<ID3D11Buffer*,Capacity> staging{};
    uint32_t captured{},pending{};
    std::array<Row,4096> events{};
};
