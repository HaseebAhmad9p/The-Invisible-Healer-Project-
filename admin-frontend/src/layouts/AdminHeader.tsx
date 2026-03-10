import { useAuth } from '@/features/auth/context/AuthContext';
import { useLocation, useNavigate } from 'react-router-dom';
import { Button } from '@/shared/components/ui/button';
import { Input } from '@/shared/components/ui/input';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/shared/components/ui/dropdown-menu';
import { Avatar, AvatarFallback } from '@/shared/components/ui/avatar';
import { Badge } from '@/shared/components/ui/badge';
import { Search, LogOut, User, Settings, ChevronRight } from 'lucide-react';

const pageTitles: Record<string, string> = {
  '/dashboard': 'Dashboard',
  '/health-issues': 'Health Issues',
  '/symptoms': 'Symptoms',
  '/blog-posts': 'Notebooks',
  '/categories': 'Categories',
  '/red-flags': 'Red Flags',
  '/remedies': 'Remedies',
  '/products': 'Products',
  '/foods': 'Foods',
  '/food-categories': 'Food Categories',
  '/videos': 'Videos',
  '/doctors': 'Doctors',
  '/consultations': 'Consultations',
  '/users': 'Users',
  '/roles': 'Roles & Policies',
  '/settings': 'Settings',
};

export function AdminHeader() {
  const { user, signOut } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const currentPath = location.pathname;
  const currentTitle =
    pageTitles[currentPath] ||
    (currentPath.startsWith('/blog-posts') ? 'Notebooks' : 'Dashboard');
  const userInitials = user?.email?.slice(0, 2).toUpperCase() || 'AD';

  const handleSignOut = async () => {
    await signOut();
    navigate('/login');
  };

  return (
    <header className="sticky top-0 z-30 flex h-14 items-center gap-4 border-b border-border bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60 px-4 lg:px-6">
      {/* Left side - Page title and breadcrumb */}
      <div className="flex items-center gap-2 lg:pl-0 pl-10">
        <span className="text-muted-foreground text-sm">Admin</span>
        <ChevronRight className="w-4 h-4 text-muted-foreground" />
        <h1 className="text-sm font-semibold">{currentTitle}</h1>
      </div>

      {/* Center - Search */}
      <div className="flex-1 flex justify-center max-w-md mx-auto">
        <div className="relative w-full">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
          <Input
            placeholder="Search..."
            className="w-full pl-9 bg-secondary/50 border-border h-9"
          />
        </div>
      </div>

      {/* Right side - Environment badges and user */}
      <div className="flex items-center gap-3">
        <div className="hidden sm:flex items-center gap-2">
          <Badge variant="outline" className="text-xs font-normal">
            PRODUCTION
          </Badge>
          <Badge variant="secondary" className="text-xs font-normal">
            main
          </Badge>
        </div>

        {/* Go to Chatbot link */}
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" className="relative h-8 w-8 rounded-full">
              <Avatar className="h-8 w-8">
                <AvatarFallback className="bg-primary text-primary-foreground text-xs">
                  {userInitials}
                </AvatarFallback>
              </Avatar>
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent className="w-56" align="end" forceMount>
            <div className="flex items-center justify-start gap-2 p-2">
              <div className="flex flex-col space-y-1 leading-none">
                <p className="text-sm font-medium">{user?.email}</p>
                <p className="text-xs text-muted-foreground">Administrator</p>
              </div>
            </div>
            <DropdownMenuSeparator />
            <DropdownMenuItem>
              <User className="mr-2 h-4 w-4" />
              Profile
            </DropdownMenuItem>
            <DropdownMenuItem>
              <Settings className="mr-2 h-4 w-4" />
              Settings
            </DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem onClick={handleSignOut} className="text-destructive">
              <LogOut className="mr-2 h-4 w-4" />
              Log out
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </header>
  );
}
