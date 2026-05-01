import { useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { cn } from '@/lib/utils';
import {
  LayoutDashboard,
  Heart,
  Stethoscope,
  FolderTree,
  AlertTriangle,
  Pill,
  Package,
  Apple,
  Users,
  Shield,
  Settings,
  ChevronDown,
  ChevronRight,
  Sparkles,
  Menu,
  X,
  PenLine,
  Video,
  UserCheck,
  CalendarClock,
} from 'lucide-react';
import { Button } from '@/shared/components/ui/button';

interface NavItem {
  title: string;
  href?: string;
  icon: React.ComponentType<{ className?: string }>;
  children?: { title: string; href: string; icon?: React.ComponentType<{ className?: string }> }[];
}

interface NavGroup {
  title: string;
  items: NavItem[];
}

const navigation: NavGroup[] = [
  {
    title: 'Project Overview',
    items: [
      { title: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
    ],
  },
  {
    title: 'Content Management',
    items: [
      { title: 'Health Issues', href: '/health-issues', icon: Heart },
      { title: 'Symptoms', href: '/symptoms', icon: Stethoscope },
      { title: 'Notebooks', href: '/blog-posts', icon: PenLine },
      { title: 'Categories', href: '/categories', icon: FolderTree },
      { title: 'Red Flags', href: '/red-flags', icon: AlertTriangle },
      { title: 'Remedies', href: '/remedies', icon: Pill },
      { title: 'Products', href: '/products', icon: Package },
      {
        title: 'Foods',
        icon: Apple,
        children: [
          { title: 'Foods', href: '/foods' },
          { title: 'Food Categories', href: '/food-categories' },
        ],
      },
      { title: 'Videos', href: '/videos', icon: Video },
    ],
  },
  {
    title: 'Professionals',
    items: [
      { title: 'Doctors', href: '/doctors', icon: UserCheck },
      { title: 'Consultations', href: '/consultations', icon: CalendarClock },
    ],
  },
  {
    title: 'Authentication / Users',
    items: [
      { title: 'Users', href: '/users', icon: Users },
      { title: 'Roles & Policies', href: '/roles', icon: Shield },
    ],
  },
  {
    title: 'System',
    items: [
      { title: 'Settings', href: '/settings', icon: Settings },
    ],
  },
];


export function AdminSidebar() {
  const location = useLocation();
  const [expandedGroups, setExpandedGroups] = useState<string[]>(['Content Management']);
  const [mobileOpen, setMobileOpen] = useState(false);

  const toggleGroup = (groupTitle: string) => {
    setExpandedGroups(prev =>
      prev.includes(groupTitle)
        ? prev.filter(g => g !== groupTitle)
        : [...prev, groupTitle]
    );
  };

  const isActive = (href: string) => location.pathname === href;
  const isGroupActive = (item: NavItem) => {
    if (item.href) return isActive(item.href);
    return item.children?.some(child => isActive(child.href));
  };

  const NavContent = () => (
    <div className="flex flex-col h-full">
      {/* Logo */}
      <div className="p-4 border-b border-sidebar-border">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg gold-gradient flex items-center justify-center">
            <Sparkles className="w-4 h-4 text-primary-foreground" />
          </div>
          <div>
            <h1 className="text-sm font-semibold text-foreground">The Invisible Healer</h1>
            <p className="text-xs text-muted-foreground">Admin Panel</p>
          </div>
        </div>
      </div>

      {/* Main Navigation */}
      <nav className="flex-1 overflow-y-auto custom-scrollbar p-2 space-y-6">
        {navigation.map((group) => (
          <div key={group.title}>
            <button
              onClick={() => toggleGroup(group.title)}
              className="flex items-center justify-between w-full px-3 py-2 text-xs font-medium text-muted-foreground uppercase tracking-wider hover:text-foreground transition-colors"
            >
              {group.title}
              {expandedGroups.includes(group.title) ? (
                <ChevronDown className="w-3 h-3" />
              ) : (
                <ChevronRight className="w-3 h-3" />
              )}
            </button>

            {expandedGroups.includes(group.title) && (
              <div className="mt-1 space-y-0.5 animate-fade-in">
                {group.items.map((item) => (
                  <div key={item.title}>
                    {item.href ? (
                      <NavLink
                        to={item.href}
                        onClick={() => setMobileOpen(false)}
                        className={({ isActive }) =>
                          cn(
                            'flex items-center gap-3 px-3 py-2 rounded-md text-sm transition-colors',
                            isActive
                              ? 'bg-sidebar-accent text-sidebar-accent-foreground'
                              : 'text-sidebar-foreground hover:bg-sidebar-accent/50 hover:text-sidebar-accent-foreground'
                          )
                        }
                      >
                        <item.icon className={cn('w-4 h-4', isGroupActive(item) && 'gold-icon')} />
                        {item.title}
                      </NavLink>
                    ) : (
                      <div className="space-y-0.5">
                        <div className="flex items-center gap-3 px-3 py-2 text-sm text-sidebar-foreground">
                          <item.icon className={cn('w-4 h-4', isGroupActive(item) && 'gold-icon')} />
                          {item.title}
                        </div>
                        <div className="ml-6 space-y-0.5 border-l border-sidebar-border pl-3">
                          {item.children?.map((child) => (
                            <NavLink
                              key={child.href}
                              to={child.href}
                              onClick={() => setMobileOpen(false)}
                              className={({ isActive }) =>
                                cn(
                                  'flex items-center gap-2 px-3 py-1.5 rounded-md text-sm transition-colors',
                                  isActive
                                    ? 'bg-sidebar-accent text-sidebar-accent-foreground'
                                    : 'text-sidebar-foreground/80 hover:bg-sidebar-accent/50 hover:text-sidebar-accent-foreground'
                                )
                              }
                            >
                              {child.title}
                            </NavLink>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
      </nav>

    </div>
  );

  return (
    <>
      {/* Mobile toggle */}
      <Button
        variant="ghost"
        size="icon"
        className="fixed top-3 left-3 z-50 lg:hidden"
        onClick={() => setMobileOpen(!mobileOpen)}
      >
        {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
      </Button>

      {/* Mobile overlay */}
      {mobileOpen && (
        <div
          className="fixed inset-0 bg-background/80 backdrop-blur-sm z-40 lg:hidden"
          onClick={() => setMobileOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={cn(
          'fixed lg:static inset-y-0 left-0 z-40 w-64 bg-sidebar border-r border-sidebar-border transition-transform lg:translate-x-0',
          mobileOpen ? 'translate-x-0' : '-translate-x-full'
        )}
      >
        <NavContent />
      </aside>
    </>
  );
}
