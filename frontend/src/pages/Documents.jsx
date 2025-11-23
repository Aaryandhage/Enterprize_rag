import { useState, useEffect } from 'react'
import { FileText, Trash2, Calendar, User } from 'lucide-react'
import { uploadAPI } from '../utils/api'
import { useAuth } from '../contexts/AuthContext'
import toast from 'react-hot-toast'
import { formatDistanceToNow } from 'date-fns'

const Documents = () => {
  const [documents, setDocuments] = useState([])
  const [loading, setLoading] = useState(true)
  const [deleting, setDeleting] = useState(null)
  const { user } = useAuth()

  useEffect(() => {
    loadDocuments()
  }, [])

  const loadDocuments = async () => {
    try {
      const response = await uploadAPI.getDocuments()
      setDocuments(response.data.documents)
    } catch (error) {
      console.error('Failed to load documents:', error)
      toast.error('Failed to load documents')
    } finally {
      setLoading(false)
    }
  }

  const handleDelete = async (docId, filename) => {
    if (!window.confirm(`Are you sure you want to delete "${filename}"?`)) {
      return
    }

    setDeleting(docId)
    try {
      await uploadAPI.deleteDocument(docId)
      setDocuments(prev => prev.filter(doc => doc.id !== docId))
      toast.success('Document deleted successfully')
    } catch (error) {
      console.error('Failed to delete document:', error)
      toast.error('Failed to delete document')
    } finally {
      setDeleting(null)
    }
  }

  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes'
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
  }

  const getFileIcon = () => {
    return <FileText className="h-5 w-5 text-blue-500" />
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  return (
    <div className="max-w-6xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Document Library</h1>
        <p className="text-gray-600">
          Manage your uploaded documents and their processing status.
        </p>
      </div>

      {documents.length === 0 ? (
        <div className="text-center py-12">
          <FileText className="mx-auto h-12 w-12 text-gray-400 mb-4" />
          <h3 className="text-lg font-medium text-gray-900 mb-2">No documents yet</h3>
          <p className="text-gray-600 mb-6">
            Upload your first document to get started with AI-powered search.
          </p>
          <a
            href="/upload"
            className="btn-primary inline-flex items-center"
          >
            Upload Documents
          </a>
        </div>
      ) : (
        <div className="bg-white shadow-sm border border-gray-200 rounded-lg overflow-hidden">
          <div className="px-6 py-4 border-b border-gray-200">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-medium text-gray-900">
                {documents.length} Document{documents.length !== 1 ? 's' : ''}
              </h2>
              <a
                href="/upload"
                className="btn-primary text-sm"
              >
                Upload More
              </a>
            </div>
          </div>

          <div className="divide-y divide-gray-200">
            {documents.map((doc) => (
              <div key={doc.id} className="px-6 py-4 hover:bg-gray-50">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-4 flex-1 min-w-0">
                    <div className="flex-shrink-0">
                      {getFileIcon(doc.file_name)}
                    </div>

                    <div className="flex-1 min-w-0">
                      <div className="flex items-center space-x-2">
                        <h3 className="text-sm font-medium text-gray-900 truncate">
                          {doc.file_name}
                        </h3>
                      </div>

                      <div className="mt-1 flex items-center space-x-4 text-xs text-gray-500">
                        <div className="flex items-center">
                          <Calendar className="h-3 w-3 mr-1" />
                          {formatDistanceToNow(new Date(doc.created_at), { addSuffix: true })}
                        </div>

                        <div className="flex items-center">
                          <User className="h-3 w-3 mr-1" />
                          Uploaded by you
                        </div>

                        <span>{formatFileSize(doc.file_size)}</span>

                        {doc.chunk_count && (
                          <span>{doc.chunk_count} chunks processed</span>
                        )}
                      </div>

                      {doc.text_preview && (
                        <div className="mt-2">
                          <p className="text-xs text-gray-600 line-clamp-2">
                            {doc.text_preview}
                          </p>
                        </div>
                      )}
                    </div>
                  </div>

                  <div className="flex items-center space-x-2 ml-4">
                    {(user?.role === 'admin' || user?.role === 'super_admin') && (
                      <button
                        onClick={() => handleDelete(doc.id, doc.file_name)}
                        disabled={deleting === doc.id}
                        className="p-2 text-gray-400 hover:text-red-500 transition-colors disabled:opacity-50"
                        title="Delete document"
                      >
                        {deleting === doc.id ? (
                          <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-red-500"></div>
                        ) : (
                          <Trash2 className="h-4 w-4" />
                        )}
                      </button>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Statistics */}
      {documents.length > 0 && (
        <div className="mt-6 grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="bg-white p-4 rounded-lg border border-gray-200">
            <div className="flex items-center">
              <FileText className="h-5 w-5 text-blue-500 mr-2" />
              <div>
                <p className="text-sm text-gray-600">Total Documents</p>
                <p className="text-lg font-semibold text-gray-900">{documents.length}</p>
              </div>
            </div>
          </div>

          <div className="bg-white p-4 rounded-lg border border-gray-200">
            <div className="flex items-center">
              <div className="h-5 w-5 bg-green-500 rounded mr-2"></div>
              <div>
                <p className="text-sm text-gray-600">Total Size</p>
                <p className="text-lg font-semibold text-gray-900">
                  {formatFileSize(documents.reduce((sum, doc) => sum + (doc.file_size || 0), 0))}
                </p>
              </div>
            </div>
          </div>

          <div className="bg-white p-4 rounded-lg border border-gray-200">
            <div className="flex items-center">
              <div className="h-5 w-5 bg-purple-500 rounded mr-2"></div>
              <div>
                <p className="text-sm text-gray-600">Processed Chunks</p>
                <p className="text-lg font-semibold text-gray-900">
                  {documents.reduce((sum, doc) => sum + (doc.chunk_count || 0), 0)}
                </p>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default Documents