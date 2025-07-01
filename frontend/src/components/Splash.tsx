import { useNavigate } from 'react-router-dom';
import { useSession } from '@descope/react-sdk';

function Splash() {
  const navigate = useNavigate();
  const { isAuthenticated } = useSession();

  // If user is already authenticated, redirect to dashboard
  if (isAuthenticated) {
    navigate('/dashboard');
    return null;
  }

  return (
    <div className="landing-page">
      {/* Header */}
      <header className="landing-header">
        <div className="header-container">
          <div className="header-brand">
            <h2>JustAsk Security</h2>
          </div>
          <nav className="header-nav">
            <button 
              className="login-button"
              onClick={() => navigate('/login')}
            >
              Sign In
            </button>
          </nav>
        </div>
      </header>

      {/* Hero Section */}
      <section className="hero-section">
        <div className="hero-container">
          <div className="hero-content">
            <h1 className="hero-title">
              AI-Powered Security Reviews
              <span className="gradient-text"> in Seconds</span>
            </h1>
            <p className="hero-subtitle">
              Paste any Notion document and get instant, comprehensive security feedback. 
              Powered by advanced AI agents that understand your code, architecture, and security best practices.
            </p>
            <div className="hero-actions">
              <button 
                className="cta-button primary"
                onClick={() => navigate('/login')}
              >
                Get Started Free
              </button>
              <button className="cta-button secondary">
                Watch Demo
              </button>
            </div>
          </div>
          <div className="hero-visual">
            <div className="hero-image-placeholder">
              <div className="placeholder-content">
                <div className="placeholder-icon">🔒</div>
                <p>Security Review Interface</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="features-section">
        <div className="features-container">
          <div className="features-header">
            <h2>How It Works</h2>
            <p>Three simple steps to secure your Notion documents</p>
          </div>
          
          <div className="features-grid">
            <div className="feature-card">
              <div className="feature-icon">
                <div className="icon-placeholder">📋</div>
              </div>
              <h3>1. Paste Your Document</h3>
              <p>
                Simply paste the URL of any Notion document you want reviewed. 
                Our system securely accesses and analyzes your content.
              </p>
              <div className="feature-image-placeholder">
                <div className="placeholder-content">
                  <p>Document Input UI</p>
                </div>
              </div>
            </div>

            <div className="feature-card">
              <div className="feature-icon">
                <div className="icon-placeholder">🤖</div>
              </div>
              <h3>2. AI Analysis</h3>
              <p>
                Advanced AI agents scan your document for security vulnerabilities, 
                compliance issues, and best practice recommendations.
              </p>
              <div className="feature-image-placeholder">
                <div className="placeholder-content">
                  <p>AI Processing Visualization</p>
                </div>
              </div>
            </div>

            <div className="feature-card">
              <div className="feature-icon">
                <div className="icon-placeholder">📊</div>
              </div>
              <h3>3. Get Results</h3>
              <p>
                Receive detailed security reports with actionable insights, 
                risk assessments, and specific recommendations for improvement.
              </p>
              <div className="feature-image-placeholder">
                <div className="placeholder-content">
                  <p>Results Dashboard</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="cta-section">
        <div className="cta-container">
          <h2>Ready to Secure Your Documents?</h2>
          <p>Join thousands of developers and security professionals who trust JustAsk Security</p>
          <button 
            className="cta-button primary large"
            onClick={() => navigate('/login')}
          >
            Start Your Free Security Review
          </button>
        </div>
      </section>

      {/* Footer */}
      <footer className="landing-footer">
        <div className="footer-container">
          <p>&copy; 2024 JustAsk Security. Built with ❤️ for developers.</p>
        </div>
      </footer>
    </div>
  );
}

export default Splash; 