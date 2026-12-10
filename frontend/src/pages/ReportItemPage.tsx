import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Camera, CheckCircle2, Lock, Sparkles, UploadCloud } from 'lucide-react';
import { apiFetch } from '../api';
import { LocationMapPicker } from '../components/LocationMapPicker';
import { Item, Match } from '../types';

const CATEGORIES = [
  'Electronics',
  'Drinkware',
  'Wallets & IDs',
  'Bags & Luggage',
  'Keys',
  'Accessories',
  'Books & Stationery',
  'Other',
];

interface ReportItemPageProps {
  mode: 'lost' | 'found';
}

export const ReportItemPage: React.FC<ReportItemPageProps> = ({ mode }) => {
  const navigate = useNavigate();
  const isLost = mode === 'lost';

  const [itemName, setItemName] = useState('');
  const [category, setCategory] = useState('Electronics');
  const [description, setDescription] = useState('');
  const [brand, setBrand] = useState('');
  const [color, setColor] = useState('');
  const [distinctiveFeatures, setDistinctiveFeatures] = useState('');
  const [privateNotes, setPrivateNotes] = useState('');
  const [itemDate, setItemDate] = useState(() => new Date().toISOString().slice(0, 16));
  const [location, setLocation] = useState('College Library');
  const [latitude, setLatitude] = useState(37.4275);
  const [longitude, setLongitude] = useState(-122.1697);
  const [contactPref, setContactPref] = useState('in_app_relay');

  const [imageUrl, setImageUrl] = useState<string | null>(null);
  const [imagePreviewAnalysis, setImagePreviewAnalysis] = useState<any>(null);
  const [uploading, setUploading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<{ item: Item; ai_analysis: any; matches_found: Match[] } | null>(null);

  const handleImageUpload = async (file: File) => {
    setError(null);
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append('file', file);
      const res = await apiFetch<{ image_url: string; preview_analysis: any }>('/api/uploads/image', {
        method: 'POST',
        body: fd,
      });
      setImageUrl(res.image_url);
      setImagePreviewAnalysis(res.preview_analysis);
    } catch (err: any) {
      setError(err.message || 'Image upload failed');
    } finally {
      setUploading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await apiFetch<{ item: Item; ai_analysis: any; matches_found: Match[] }>('/api/items', {
        method: 'POST',
        body: JSON.stringify({
          item_type: mode,
          item_name: itemName,
          category,
          description,
          image_url: imageUrl,
          brand: brand || null,
          color: color || null,
          distinctive_features: distinctiveFeatures || null,
          private_verification_notes: privateNotes || null,
          location,
          latitude,
          longitude,
          contact_preference: contactPref,
          item_date: new Date(itemDate).toISOString(),
        }),
      });
      setResult(res);
    } catch (err: any) {
      setError(err.message || 'Failed to submit report');
    } finally {
      setSubmitting(false);
    }
  };

  if (result) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-10 space-y-6">
        <div className="glass-card rounded-3xl p-7 border-emerald-500/35 space-y-4">
          <div className="flex items-center gap-3 text-emerald-300">
            <CheckCircle2 className="w-7 h-7" />
            <div>
              <h1 className="font-display text-2xl font-bold text-white">
                {isLost ? 'Lost' : 'Found'} Item Indexed by FindIt AI
              </h1>
              <p className="text-xs text-slate-400">
                Report Analysis, Fraud Detection, Matching & Notification Agents have completed execution.
              </p>
            </div>
          </div>

          <div className="p-4 rounded-2xl bg-navy-950/70 border border-white/10 text-xs space-y-2">
            <div className="font-semibold text-electric-400 flex items-center gap-1.5">
              <Sparkles className="w-4 h-4" />
              Extracted AI Attributes ({result.ai_analysis?.ai_mode || 'simulated'} mode)
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-slate-300">
              <div>Category: <strong className="text-white">{result.ai_analysis?.detected_category}</strong></div>
              <div>Brand: <strong className="text-white">{result.ai_analysis?.detected_brand}</strong></div>
              <div>Color: <strong className="text-white">{result.ai_analysis?.detected_color}</strong></div>
            </div>
            {result.ai_analysis?.keywords?.length > 0 && (
              <div className="flex flex-wrap gap-1.5 pt-1">
                {result.ai_analysis.keywords.map((kw: string) => (
                  <span key={kw} className="px-2 py-0.5 rounded-full bg-violet-500/20 text-violet-300 text-[11px]">
                    #{kw}
                  </span>
                ))}
              </div>
            )}
          </div>

          <div className="p-4 rounded-2xl bg-electric-500/10 border border-electric-500/30 text-sm">
            <strong className="text-white">
              Autonomous Matching Result: {result.matches_found.length} potential match(es) detected
            </strong>
            {result.matches_found.length > 0 && (
              <p className="text-xs text-slate-300 mt-1">
                Top confidence score: <strong className="text-electric-400">{result.matches_found[0].overall_score}%</strong> (
                {result.matches_found[0].confidence_label})
              </p>
            )}
          </div>

          <div className="flex flex-wrap gap-3 pt-2">
            <button
              type="button"
              onClick={() => navigate('/matches')}
              className="glow-gradient-btn px-5 py-2.5 rounded-xl text-xs font-semibold text-white"
            >
              View AI Matching Dashboard
            </button>
            <button
              type="button"
              onClick={() => navigate('/dashboard')}
              className="px-5 py-2.5 rounded-xl text-xs font-semibold bg-white/10 text-slate-200 hover:bg-white/15"
            >
              Return to Dashboard
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-8">
      <div className="glass-card rounded-3xl p-6 sm:p-8">
        <div className="mb-6">
          <span
            className={`inline-block px-3 py-1 rounded-full text-xs font-semibold border mb-2 ${
              isLost
                ? 'bg-rose-500/15 text-rose-300 border-rose-500/35'
                : 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35'
            }`}
          >
            {isLost ? 'Lost Belonging Intake' : 'Found Belonging Intake'}
          </span>
          <h1 className="font-display text-2xl sm:text-3xl font-bold text-white">
            {isLost ? 'Report a Lost Item' : 'Report a Found Item'}
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            {isLost
              ? 'Provide details and an optional photo. Our AI agents will immediately scan found items across the network.'
              : 'Do not disclose sensitive identifying details publicly. Keep unique secrets private for AI ownership verification.'}
          </p>
        </div>

        {error && (
          <div className="mb-5 p-3 rounded-xl bg-rose-500/15 border border-rose-500/40 text-xs text-rose-200">{error}</div>
        )}

        <form onSubmit={handleSubmit} className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                {isLost ? 'Item Name *' : 'Found Item Name *'}
              </label>
              <input
                type="text"
                required
                value={itemName}
                onChange={(e) => setItemName(e.target.value)}
                placeholder={isLost ? 'e.g., Samsung Galaxy Smartphone' : 'e.g., Android Smartphone'}
                className="w-full px-3.5 py-2.5 rounded-xl bg-navy-950/90 border border-white/15 text-sm text-white focus:outline-none focus:border-electric-400"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Item Category *</label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl bg-navy-950/90 border border-white/15 text-sm text-white focus:outline-none focus:border-electric-400"
              >
                {CATEGORIES.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                {isLost ? 'Brand' : 'Brand (if known)'}
              </label>
              <input
                type="text"
                value={brand}
                onChange={(e) => setBrand(e.target.value)}
                placeholder="e.g., Samsung, Apple, Hydro Flask"
                className="w-full px-3.5 py-2.5 rounded-xl bg-navy-950/90 border border-white/15 text-sm text-white focus:outline-none focus:border-electric-400"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Color</label>
              <input
                type="text"
                value={color}
                onChange={(e) => setColor(e.target.value)}
                placeholder="e.g., Black, Blue, Silver"
                className="w-full px-3.5 py-2.5 rounded-xl bg-navy-950/90 border border-white/15 text-sm text-white focus:outline-none focus:border-electric-400"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Description *</label>
            <textarea
              required
              rows={3}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder={
                isLost
                  ? 'Describe appearance, surroundings, and context (e.g., Black Samsung phone with a small crack near the bottom-right corner).'
                  : 'General public description without exposing secret identifiers.'
              }
              className="w-full px-3.5 py-2.5 rounded-xl bg-navy-950/90 border border-white/15 text-sm text-white focus:outline-none focus:border-electric-400"
            />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                {isLost ? 'Distinguishing Characteristics' : 'Additional Observations'}
              </label>
              <input
                type="text"
                value={distinctiveFeatures}
                onChange={(e) => setDistinctiveFeatures(e.target.value)}
                placeholder="e.g., Small scratch on hinge, matte case"
                className="w-full px-3.5 py-2.5 rounded-xl bg-navy-950/90 border border-white/15 text-sm text-white focus:outline-none focus:border-electric-400"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                {isLost ? 'Lost Date & Time *' : 'Found Date & Time *'}
              </label>
              <input
                type="datetime-local"
                required
                value={itemDate}
                onChange={(e) => setItemDate(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl bg-navy-950/90 border border-white/15 text-sm text-white focus:outline-none focus:border-electric-400"
              />
            </div>
          </div>

          {/* Encrypted Private Verification Info */}
          <div className="p-4 rounded-2xl bg-violet-500/10 border border-violet-500/30 space-y-2">
            <label className="flex items-center gap-1.5 text-xs font-semibold text-violet-300">
              <Lock className="w-3.5 h-3.5" />
              Confidential Ownership Verification Details (Encrypted — Never Shown Publicly)
            </label>
            <input
              type="text"
              value={privateNotes}
              onChange={(e) => setPrivateNotes(e.target.value)}
              placeholder="e.g., Lockscreen photo, hidden engraving, items inside pocket, exact sticker text"
              className="w-full px-3.5 py-2.5 rounded-xl bg-navy-950/90 border border-violet-500/30 text-sm text-white focus:outline-none focus:border-violet-400"
            />
          </div>

          {/* Image Upload */}
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Upload Item Photograph (Computer Vision)</label>
            <div className="flex flex-col sm:flex-row gap-4 items-center p-4 rounded-2xl border border-dashed border-electric-500/40 bg-navy-950/60">
              <label className="cursor-pointer flex items-center gap-2 px-4 py-2.5 rounded-xl bg-electric-500/20 text-electric-400 text-xs font-semibold hover:bg-electric-500/30">
                <UploadCloud className="w-4 h-4" />
                <span>{uploading ? 'Analyzing Image...' : 'Choose Image'}</span>
                <input
                  type="file"
                  accept="image/png,image/jpeg,image/webp,image/gif"
                  className="hidden"
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    if (f) handleImageUpload(f);
                  }}
                />
              </label>

              {imageUrl ? (
                <div className="flex items-center gap-3">
                  <img src={imageUrl} alt="Uploaded preview" className="w-16 h-16 rounded-xl object-cover border border-white/15" />
                  <div className="text-xs text-slate-300">
                    <div className="text-emerald-300 font-semibold flex items-center gap-1">
                      <Camera className="w-3.5 h-3.5" /> CV Signature Extracted
                    </div>
                    {imagePreviewAnalysis && (
                      <div className="text-slate-400 mt-0.5">
                        Dominant Tone: {imagePreviewAnalysis.dominant_color} • {imagePreviewAnalysis.width}×{imagePreviewAnalysis.height}
                      </div>
                    )}
                  </div>
                </div>
              ) : (
                <span className="text-xs text-slate-400">PNG, JPG, WEBP up to 8 MB. Optional but boosts image matching accuracy.</span>
              )}
            </div>
          </div>

          {/* Location + Interactive Radar Map */}
          <div className="space-y-3">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">
                  {isLost ? 'Lost Location *' : 'Found Location *'}
                </label>
                <input
                  type="text"
                  required
                  value={location}
                  onChange={(e) => setLocation(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl bg-navy-950/90 border border-white/15 text-sm text-white focus:outline-none focus:border-electric-400"
                />
              </div>
              {isLost && (
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1.5">Contact Preference</label>
                  <select
                    value={contactPref}
                    onChange={(e) => setContactPref(e.target.value)}
                    className="w-full px-3.5 py-2.5 rounded-xl bg-navy-950/90 border border-white/15 text-sm text-white focus:outline-none focus:border-electric-400"
                  >
                    <option value="in_app_relay">In-App Privacy Relay (Recommended)</option>
                    <option value="email_after_consent">Email After Mutual Consent</option>
                  </select>
                </div>
              )}
            </div>

            <LocationMapPicker
              location={location}
              latitude={latitude}
              longitude={longitude}
              onChange={(loc, lat, lng) => {
                setLocation(loc);
                setLatitude(lat);
                setLongitude(lng);
              }}
            />
          </div>

          <button
            type="submit"
            disabled={submitting || uploading}
            className="w-full glow-gradient-btn py-3.5 rounded-2xl text-sm font-semibold text-white disabled:opacity-60"
          >
            {submitting ? 'Running AI Agents & Scoring Matches...' : `Submit ${isLost ? 'Lost' : 'Found'} Item Report`}
          </button>
        </form>
      </div>
    </div>
  );
};
