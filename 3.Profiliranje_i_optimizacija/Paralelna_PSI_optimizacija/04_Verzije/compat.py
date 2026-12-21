from pathlib import Path
import re
src=Path('../../../reference/psi/include/psi')
def patch(name,func):
    path=Path('compat/psi')/name
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(func((src/name).read_text(encoding='utf8')),encoding='utf8')
patch('kd_tree.h',lambda s:s[:s.index('template <typename leaf_type, typename interior_type, bool granularity,')]+'friend base_type;\n'+s[s.index('/* The split rule calls'):])
patch('base_tree_impl/knn_query.hpp',lambda s:s.replace('typename base_tree<Traits, DerivedTree>::hyper_plane_type>', 'hyper_plane_type>'))
