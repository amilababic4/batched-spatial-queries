#pragma once

#include <algorithm>
#include <cstddef>
#include <vector>

#include "common/podaci.h"
#include "psi/dependence/tree_node.h"

namespace p07 {

// Flatten the immutable PSI tree and group IDs in depth-first order.
// Each subtree can then append its IDs as one contiguous range.
template<class Tree>
class BulkIdIndex {
public:
    explicit BulkIdIndex(const Tree& tree) {
        const auto* root = tree.get_root();
        if (root && root->size != 0) {
            ids_.reserve(root->size);
            coordinates_.reserve(root->size);
            append_node(root);
        }
    }

    void query(const Rect& r, bool valid, std::vector<int>& out) const {
        out.clear();
        if (valid && !nodes_.empty()) append_matches(0, r, out);
    }

private:
    using Leaf = typename Tree::leaf_type;
    using Inner = typename Tree::interior_type;

    struct Coordinates { double x, y; };
    struct Entry {
        Rect bounds{};
        std::size_t first = 0, end = 0;
        std::size_t left = 0, right = 0;
    };

    std::size_t append_node(const psi::node* node) {
        const std::size_t index = nodes_.size();
        nodes_.emplace_back();
        Entry entry;
        entry.first = ids_.size();
        if (node->is_leaf) {
            const auto& leaf = *static_cast<const Leaf*>(node);
            const auto& first = leaf.pts[0];
            entry.bounds = {first[0], first[1], first[0], first[1]};
            if (leaf.is_dummy) {
                ids_.insert(ids_.end(), node->size, first.aug.id);
                coordinates_.insert(coordinates_.end(), node->size, {first[0], first[1]});
            } else {
                for (std::size_t i = 0; i < node->size; ++i) {
                    const auto& point = leaf.pts[i];
                    ids_.push_back(point.aug.id);
                    coordinates_.push_back({point[0], point[1]});
                    const auto& [x, y] = coordinates_.back();
                    auto& b = entry.bounds;
                    b = {std::min(b.xmin, x), std::min(b.ymin, y),
                         std::max(b.xmax, x), std::max(b.ymax, y)};
                }
            }
        } else {
            const auto& inner = *static_cast<const Inner*>(node);
            if (inner.left->size != 0) entry.left = append_node(inner.left);
            if (inner.right->size != 0) entry.right = append_node(inner.right);
            if (entry.left && entry.right) {
                const auto& a = nodes_[entry.left].bounds;
                const auto& b = nodes_[entry.right].bounds;
                entry.bounds = {std::min(a.xmin, b.xmin), std::min(a.ymin, b.ymin),
                                std::max(a.xmax, b.xmax), std::max(a.ymax, b.ymax)};
            } else {
                entry.bounds = nodes_[std::max(entry.left, entry.right)].bounds;
            }
        }
        entry.end = ids_.size();
        nodes_[index] = entry;
        return index;
    }

    void append_matches(std::size_t index, const Rect& r, std::vector<int>& out) const {
        const auto& node = nodes_[index];
        const auto& b = node.bounds;
        if (b.xmax < r.xmin || b.xmin > r.xmax || b.ymax < r.ymin || b.ymin > r.ymax) return;
        if (b.xmin >= r.xmin && b.xmax <= r.xmax && b.ymin >= r.ymin && b.ymax <= r.ymax) {
            out.insert(out.end(), ids_.data() + node.first, ids_.data() + node.end);
            return;
        }
        if (node.left || node.right) {
            if (node.left) append_matches(node.left, r, out);
            if (node.right) append_matches(node.right, r, out);
        } else {
            for (std::size_t i = node.first; i < node.end; ++i) {
                if (unutra(coordinates_[i].x, coordinates_[i].y, r)) out.push_back(ids_[i]);
            }
        }
    }

    std::vector<Entry> nodes_;
    std::vector<Coordinates> coordinates_;
    std::vector<int> ids_;
};

}  // namespace p07
