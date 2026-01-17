import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { CustomThemeProvider } from './context/ThemeContext';
import Layout from './components/Layout';
import PrivateRoute from './components/PrivateRoute';
import Dashboard from './pages/Dashboard';
import SectionsPage from './pages/SectionsPage';
import ContentPage from './pages/ContentPage';
import UsersPage from './pages/UsersPage';
import CategoriesPage from './pages/CategoriesPage';
import WelcomePage from './pages/WelcomePage';
import FavoritesPage from './pages/FavoritesPage';
import AnalyticsPage from './pages/AnalyticsPage';
import SettingsPage from './pages/SettingsPage';
import SystemPage from './pages/SystemPage';
import CampaignPage from './pages/CampaignPage';
import LoginPage from './pages/LoginPage';
import TagsPage from './pages/TagsPage';
import StructurePage from './pages/StructurePage';
import RegistrationRoute from './components/RegistrationRoute';
import InitialRoute from './components/InitialRoute';

function App() {
  return (
    <CustomThemeProvider>
      <Router>
        <Routes>
          <Route path="/" element={<InitialRoute />} />
          <Route path="/registration" element={<RegistrationRoute />} />
          <Route path="/login" element={<LoginPage />} />

          <Route element={<PrivateRoute />}>
            <Route element={<Layout />}>
              <Route index element={<Dashboard />} />
              <Route path="/content" element={<ContentPage />} />
              <Route path="/categories" element={<CategoriesPage />} />
              <Route path="/sections" element={<SectionsPage />} />
              <Route path="/welcome" element={<WelcomePage />} />
              <Route path="/favorites" element={<FavoritesPage />} />
              <Route path="/users" element={<UsersPage />} />
              <Route path="/tags" element={<TagsPage />} />
              <Route path="/structure" element={<StructurePage />} />
              <Route path="/analytics" element={<AnalyticsPage />} />
              <Route path="/settings" element={<SettingsPage />} />
              <Route path="/system" element={<SystemPage />} />
              <Route path="/campaign" element={<CampaignPage />} />
            </Route>
          </Route>
        </Routes>
      </Router>
    </CustomThemeProvider>
  );
}

export default App;
