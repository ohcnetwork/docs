import React from 'react';
import {useThemeConfig} from '@docusaurus/theme-common';
import {useNavbarMobileSidebar} from '@docusaurus/theme-common/internal';
import NavbarItem from '@theme/NavbarItem';
import HandbookNavbarBack from '@site/src/components/HandbookNavbarBack';
import {useActiveHandbook} from '@site/src/utils/useActiveHandbook';

function useNavbarItems() {
  return useThemeConfig().navbar.items;
}

export default function NavbarMobilePrimaryMenu() {
  const mobileSidebar = useNavbarMobileSidebar();
  const activeHandbook = useActiveHandbook();
  const items = useNavbarItems();

  if (activeHandbook) {
    return (
      <ul className="menu__list">
        <li className="menu__list-item">
          <HandbookNavbarBack
            handbook={activeHandbook}
            onNavigate={() => mobileSidebar.toggle()}
          />
        </li>
      </ul>
    );
  }

  return (
    <ul className="menu__list">
      {items.map((item, i) => (
        <NavbarItem
          mobile
          {...item}
          onClick={() => mobileSidebar.toggle()}
          key={i}
        />
      ))}
    </ul>
  );
}
